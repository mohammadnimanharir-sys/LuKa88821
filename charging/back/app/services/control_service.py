"""
远程控制服务
下发指令到华为云 IoT，跟踪指令状态

设计原则（MQTT 设备专用）：
- 使用华为云同步命令 API（POST /commands），等待设备 MQTT 响应（1-2 秒）
- 设备响应后立即标记命令成功、更新 Redis 快照、推送 WebSocket（乐观确认）
- AMQP 属性上报（10-15 秒）作为备用确认通道（幂等，已确认的命令会被跳过）
- 如果同步命令失败（设备离线/超时），立即推送失败通知给前端
"""
import uuid
import time
import threading
from datetime import datetime, timedelta
from app.extensions import db
from app.models.command import Command


def send_control_command(device, command_name, user_id=None, system=False):
    """
    发送控制指令（MQTT 设备专用，非阻塞）
    :param device: Device 实例
    :param command_name: cutoff / resume / reset
    :param user_id: 操作用户 ID（system=True 时可为 None）
    :param system: 是否系统自动触发
    :return: {'success': bool, 'message': str}
    """
    request_id = str(uuid.uuid4()).replace('-', '')

    cmd = Command(
        device_id  = device.id,
        user_id    = user_id or 0,
        command    = command_name,
        request_id = request_id,
        status     = 'pending',
        sent_at    = datetime.utcnow()
    )
    db.session.add(cmd)
    db.session.commit()

    # 将 pending 命令存入 Redis，用于 AMQP 属性上报时快速关联
    try:
        from app.utils.redis_client import redis_client
        redis_client.set_json(f'pending_cmd:{device.device_id}', {
            'request_id': request_id,
            'command': command_name,
            'sent_at': int(time.time()),
            'expected_relay': False if command_name == 'cutoff' else True,
        }, ttl=300)
    except Exception as e:
        print(f'[control] Redis 存储 pending 命令失败: {e}')

    # ===== 乐观更新：同步执行 Redis + WS，在返回之前完成 =====
    _sync_relay_to_redis(device.device_id, command_name,
                        False if command_name == 'cutoff' else True,
                        0.0 if command_name == 'cutoff' else None)

    # 立即推送乐观确认（成功），前端收到后立即结束 loading
    try:
        from app.websocket.realtime import push_command_result
        push_command_result(
            device_id=device.device_id,
            command=command_name,
            request_id=request_id,
            success=True,
            result_code=0,
        )
        print(f'[control] 乐观确认推送WS: device={device.device_id}, cmd={command_name}')
    except Exception as e:
        print(f'[control] WebSocket 乐观推送失败: {e}')

    # 乐观确认后立即删除 pending_cmd，防止后台线程失败时重复推送
    try:
        from app.utils.redis_client import redis_client
        redis_client.delete(f'pending_cmd:{device.device_id}')
        print(f'[control] 乐观确认后删除 pending_cmd，防止重复推送')
    except Exception as e:
        print(f'[control] 删除 pending_cmd 失败: {e}')

    # ===== 后台：华为云同步命令（不阻塞调用方） =====
    from flask import current_app
    app = current_app._get_current_object()

    def _publish_task():
        with app.app_context():
            try:
                from app.services.iot.mqtt_handler import publish_command
                ok = publish_command(device.device_id, request_id, command_name)
                if ok:
                    cmd_rec = Command.query.filter_by(request_id=request_id).first()
                    if cmd_rec:
                        cmd_rec.status = 'success'
                        cmd_rec.response = 'device responded via sync command API'
                        cmd_rec.acked_at = datetime.utcnow()
                        db.session.commit()
                    try:
                        from app.utils.redis_client import redis_client
                        redis_client.delete(f'pending_cmd:{device.device_id}')
                    except Exception:
                        pass
                    print(f'[control] 同步命令设备已回复: device={device.device_id}, cmd={command_name}')
                else:
                    print(f'[control] 同步命令失败，悲观纠正: device={device.device_id}, cmd={command_name}')
                    cmd_rec = Command.query.filter_by(request_id=request_id).first()
                    if cmd_rec:
                        cmd_rec.status = 'failed'
                        cmd_rec.response = '同步命令失败（设备可能离线或超时）'
                        cmd_rec.acked_at = datetime.utcnow()
                        db.session.commit()
                    try:
                        from app.utils.redis_client import redis_client
                        # 检查是否已被乐观确认覆盖（pending_cmd 已被删除）
                        if not redis_client.exists(f'pending_cmd:{device.device_id}'):
                            print(f'[control] 同步命令失败，但 pending_cmd 已不存在，跳过失败推送（乐观确认已覆盖）')
                            return
                        redis_client.delete(f'pending_cmd:{device.device_id}')
                    except Exception:
                        pass
                    try:
                        from app.websocket.realtime import push_command_result
                        push_command_result(
                            device_id=device.device_id,
                            command=command_name,
                            request_id=request_id,
                            success=False,
                            result_code=1,
                        )
                    except Exception as e:
                        print(f'[control] WebSocket 推送失败结果失败: {e}')
            except Exception as e:
                print(f'[control] _publish_task 异常: {e}')
                import traceback
                traceback.print_exc()

    try:
        import eventlet
        eventlet.spawn(_publish_task)
    except ImportError:
        t = threading.Thread(target=_publish_task)
        t.daemon = True
        t.start()

    return {'success': True, 'message': f'{command_name} 指令已发送'}


def handle_property_confirm_command(device_id, relay_status, current):
    """
    通过 AMQP 属性上报快速确认命令执行结果（快速通道）。

    设备属性上报周期约 10-15 秒，比 MQTT 命令响应通道（5-10 秒）更快。
    如果 pending 命令的期望状态匹配，立即标记命令为成功并推送 WebSocket。

    :param device_id: 设备云端 ID
    :param relay_status: 属性上报中的 relay_status
    :param current: 属性上报中的 current（切断充电后应为 0）
    """
    try:
        from app.utils.redis_client import redis_client
        from app.models.command import Command

        pending = redis_client.get_json(f'pending_cmd:{device_id}')
        if not pending:
            return  # 没有待确认的命令

        # 取出 request_id
        request_id = pending.get('request_id', '')

        # 检查命令是否已被同步 API 路径确认（已标记为 success/failed）
        cmd_rec = Command.query.filter_by(request_id=request_id).first()
        if cmd_rec and cmd_rec.status in ('success', 'failed'):
            print(f'[control] 属性上报确认跳过(request_id={request_id}): '
                  f'status={cmd_rec.status}，同步API已处理')
            redis_client.delete(f'pending_cmd:{device_id}')
            return

        cmd_name = pending.get('command', '')
        expected_relay = pending.get('expected_relay')

        if expected_relay is None:
            return

        # 检查 relay_status 是否达到预期
        success = (relay_status == expected_relay)

        print(f'[control] 属性上报确认命令: device={device_id}, command={cmd_name}, '
              f'request_id={request_id}, relay_status={relay_status}, expected={expected_relay}, '
              f'success={success}')

        if success:
            # 从 Redis 删除 pending 命令（已确认）
            redis_client.delete(f'pending_cmd:{device_id}')

            # 更新 Command 记录
            cmd = Command.query.filter_by(request_id=request_id).first()
            if cmd:
                cmd.status = 'success'
                cmd.response = f'confirmed via property report (relay_status={relay_status})'
                cmd.acked_at = datetime.utcnow()
                db.session.commit()
                print(f'[control] 命令确认成功(request_id={request_id}): relay_status={relay_status}')

            # 同步 Redis realtime 快照
            _sync_relay_to_redis(device_id, cmd_name, relay_status, current)

            # 推送 WebSocket 通知前端
            try:
                from app.models.device import Device
                from app.websocket.realtime import push_command_result
                device = Device.query.filter_by(device_id=device_id).first()
                if device:
                    push_command_result(
                        device_id=device_id,
                        command=cmd_name,
                        request_id=request_id,
                        success=True,
                        result_code=0,
                    )
            except Exception as e:
                print(f'[control] WebSocket 推送命令结果失败: {e}')
        else:
            # relay_status 还未达到预期，继续等待下次属性上报
            print(f'[control] 命令尚未生效，等待下次属性上报: relay_status={relay_status}, expected={expected_relay}')
    except Exception as e:
        print(f'[control] handle_property_confirm_command 异常: {e}')


def _sync_relay_to_redis(device_id, command_name, relay_status, current):
    """将 relay_status 变化同步到 Redis realtime 快照"""
    try:
        from app.utils.redis_client import redis_client
        import time as _time
        frame = redis_client.get_json(f'realtime:{device_id}') or {}
        data = dict(frame.get('data') or {})
        data['relay_status'] = relay_status
        if relay_status is False:
            data['current'] = 0.0
            data['power'] = 0.0
            # 切断后 status 同步为 online，让前端快照轮询能立即感知
            data['status'] = 'online'
        elif relay_status is True:
            # 恢复充电，让前端快照轮询能立即感知
            data['status'] = 'charging'
        frame['data'] = data
        frame['timestamp'] = int(_time.time())
        redis_client.set_json(f'realtime:{device_id}', frame, ttl=300)
        print(f'[control] Redis realtime 已同步: device={device_id}, relay_status={relay_status}, status={data["status"]}')
    except Exception as e:
        print(f'[control] _sync_relay_to_redis 失败: {e}')


def handle_command_response(request_id, payload):
    """
    处理设备返回的指令响应（慢速通道，备用）。
    华为云 IoTDA 异步命令 API 的 command.response 可能存在两种情况：
    1. 云端队列确认（设备还未执行）：result_code=0 但 paras 里没有设备实际状态
    2. 设备真正执行后的响应：result_code=0 + paras.relay_status 匹配期望值

    策略：仅当 result_code=0 且 paras.relay_status 与期望值匹配时才标记成功；
    否则只记录日志，由快速通道（AMQP 属性上报 relay_status 变化）做最终确认。

    :param request_id: 命令请求 ID
    :param payload: AMQP command.response 消息体
    """
    try:
        from app.utils.redis_client import redis_client

        device_id = payload.get('device_id') or payload.get('notify_data', {}).get('header', {}).get('device_id', '')

        # 【关键】快速通道（handle_property_confirm_command）先于慢速通道执行：
        # 如果 pending_cmd 键已不存在，说明快速通道已处理过，立即跳过避免重复推送
        if device_id and not redis_client.exists(f'pending_cmd:{device_id}'):
            print(f'[control] command.response 跳过(request_id={request_id}): '
                  f'快速通道已处理，pending_cmd 键已删除')
            return

        # 获取 pending 命令的期望状态
        pending = redis_client.get_json(f'pending_cmd:{device_id or ""}')
        expected_relay = None
        if pending:
            expected_relay = pending.get('expected_relay')

        # 优先从 paras 获取设备实际执行状态
        paras = payload.get('body', {}).get('paras', {}) or payload.get('paras', {})
        resp_relay_status = paras.get('relay_status')

        result_code = payload.get('body', {}).get('result_code')
        if result_code is None:
            result_code = payload.get('result_code', -1)

        print(f'[control] command.response: request_id={request_id}, result_code={result_code}, '
              f'device_id={device_id}, resp_relay_status={resp_relay_status}, expected_relay={expected_relay}')

        # 如果响应中包含 relay_status，检查是否与期望值匹配
        if resp_relay_status is not None and expected_relay is not None:
            success = (resp_relay_status == expected_relay)
            response_note = f'relay_status={resp_relay_status} (expected {expected_relay})'
        elif result_code == 0:
            # 云端响应 result_code=0 但没有设备实际状态，保守处理：
            # 标记为 executing，等快速通道（属性上报 relay_status 变化）最终确认
            success = None  # 待确认
            response_note = 'cloud ack (awaiting device property confirm)'
        else:
            success = (result_code == 0)
            response_note = f'result_code={result_code}'

        print(f'[control] command.response 确认: success={success}, note={response_note}')

        # 清除 Redis 中的 pending 命令（避免快速通道重复确认）
        if device_id:
            redis_client.delete(f'pending_cmd:{device_id}')

        # 查询命令记录
        cmd = Command.query.filter_by(request_id=request_id).first()
        if not cmd:
            print(f'[control] command.response: 未找到 request_id={request_id} 对应的命令记录')
            return

        if success is True:
            cmd.status = 'success'
            cmd.response = f'confirmed via command.response, {response_note}'
            cmd.acked_at = datetime.utcnow()
            db.session.commit()
            print(f'[control] 命令确认成功(request_id={request_id}): {response_note}')

            # 同步 Redis realtime
            _sync_command_to_redis(cmd)

            # 推送 WebSocket
            try:
                from app.models.device import Device
                device = Device.query.get(cmd.device_id)
                if device:
                    from app.websocket.realtime import push_command_result
                    push_command_result(
                        device_id=device.device_id,
                        command=cmd.command,
                        request_id=request_id,
                        success=True,
                        result_code=0,
                    )
            except Exception as e:
                print(f'[control] WebSocket 推送失败: {e}')

        elif success is False:
            # relay_status 不匹配，标记失败
            cmd.status = 'failed'
            cmd.response = f'command.response relay_status mismatch: {response_note}'
            cmd.acked_at = datetime.utcnow()
            db.session.commit()
            print(f'[control] 命令执行失败(request_id={request_id}): {response_note}')

            try:
                from app.models.device import Device
                device = Device.query.get(cmd.device_id)
                if device:
                    from app.websocket.realtime import push_command_result
                    push_command_result(
                        device_id=device.device_id,
                        command=cmd.command,
                        request_id=request_id,
                        success=False,
                        result_code=1,
                    )
            except Exception:
                pass
        else:
            # success is None：云端确认但无设备状态，仅记录，不标记成功
            cmd.response = f'command.response cloud ack only: {response_note}'
            db.session.commit()
            print(f'[control] 命令已到达设备，等待属性上报最终确认(request_id={request_id})')

    except Exception as e:
        print(f'[control] handle_command_response 异常: {e}')
        import traceback
        traceback.print_exc()


def _sync_command_to_redis(cmd):
    """
    命令执行成功后，立即更新 Redis realtime 快照中的相关字段，
    避免等到下次属性上报才反映状态变化。
    """
    try:
        from app.models.device import Device
        from app.utils.redis_client import redis_client

        device = Device.query.get(cmd.device_id)
        if not device:
            return

        frame = redis_client.get_json(f'realtime:{device.device_id}') or {}
        data = dict(frame.get('data') or {})

        if cmd.command == 'cutoff':
            data['relay_status'] = False
            # 切断后充电电流应为 0
            data['current'] = 0.0
            data['power'] = 0.0
            # 同步 status，让前端快照轮询能立即感知状态变化
            data['status'] = 'online'
        elif cmd.command in ('resume', 'reset'):
            data['relay_status'] = True
            data['status'] = 'charging'

        import time as _time
        frame['data'] = data
        frame['timestamp'] = int(_time.time())
        redis_client.set_json(f'realtime:{device.device_id}', frame, ttl=300)

        print(f'[control] Redis realtime 已同步: device={device.device_id}, command={cmd.command}')
    except Exception as e:
        print(f'[control] _sync_command_to_redis 失败: {e}')
