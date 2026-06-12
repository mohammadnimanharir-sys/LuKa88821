"""
远程控制 API

乐观确认架构（2026-05-11 v3）：
- 在 HTTP 请求返回之前，主线程中直接执行 Redis 乐观更新
- 前端轮询 2~3 秒内即可读到新状态，loading 立即消失
- 华为云命令下发放到后台协程，不阻塞 HTTP 响应
- 失败时推送 WebSocket 失败通知，覆盖乐观确认
"""
import uuid
import time
import threading
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from app.extensions import db
from app.models.device import Device
from app.models.command import Command
from app.utils.response import success, error
from app.utils.jwt_identity import current_user_id, current_user_role

control_bp = Blueprint('control', __name__)


def _update_redis_realtime(device_id, command_name):
    """立即更新 Redis realtime 快照，让前端轮询能立即感知"""
    try:
        from app.utils.redis_client import redis_client
        import time as _time
        frame = redis_client.get_json(f'realtime:{device_id}') or {}
        data = dict(frame.get('data') or {})
        if command_name == 'cutoff':
            data['relay_status'] = False
            data['current'] = 0.0
            data['power'] = 0.0
            data['status'] = 'online'
        elif command_name in ('resume', 'reset'):
            data['relay_status'] = True
            data['status'] = 'charging'
        frame['data'] = data
        frame['timestamp'] = int(_time.time())
        redis_client.set_json(f'realtime:{device_id}', frame, ttl=300)
        print(f'[control] Redis realtime 已同步: device={device_id}, command={command_name}')
    except Exception as e:
        print(f'[control] _update_redis_realtime 失败: {e}')


def _do_control(command_name):
    from flask import current_app

    user_id   = current_user_id()
    device_id = (request.json or {}).get('device_id', '').strip()

    if not device_id:
        return error('缺少 device_id')

    device = Device.query.filter_by(device_id=device_id).first()
    if not device:
        return error('设备不存在')

    role = current_user_role()
    if role != 'property' and device.owner_id != user_id:
        return error('无权操作该设备', 403, 403)

    request_id = str(uuid.uuid4()).replace('-', '')

    # ===== 乐观更新：在 HTTP 返回之前，主线程中直接执行 =====
    try:
        # 写 DB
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

        # 立即更新 Redis（前端下次轮询就能读到）
        _update_redis_realtime(device.device_id, command_name)

        # pending 命令存 Redis（供后台线程检查，避免重复推送）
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

        # 立即推 WebSocket（如果前端有连接的话）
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
    except Exception as e:
        # 乐观更新过程中任何异常都不应阻止 HTTP 响应返回
        # 华为云命令下发仍然会在后台线程中尝试执行
        print(f'[control] 乐观更新过程异常（不影响响应）: {e}')
        import traceback
        traceback.print_exc()

    # ===== 后台：调用华为云同步命令（不阻塞 HTTP 响应） =====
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
                    # 悲观纠正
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

    # 用 eventlet.spawn（eventlet 环境）或 threading.Thread（其他环境）
    try:
        import eventlet
        eventlet.spawn(_publish_task)
    except ImportError:
        t = threading.Thread(target=_publish_task)
        t.daemon = True
        t.start()

    # 返回中附带最新 Redis 快照，让前端立即感知状态变化（尤其对小程序无 WS 的场景）
    snapshot = None
    try:
        from app.utils.redis_client import redis_client
        snapshot = redis_client.get_json(f'realtime:{device.device_id}')
    except Exception:
        pass
    return jsonify({'code': 200, 'message': '指令已发送', 'data': {'request_id': request_id, 'snapshot': snapshot}}), 200


@control_bp.post('/cutoff')
@jwt_required()
def cutoff():
    return _do_control('cutoff')


@control_bp.post('/resume')
@jwt_required()
def resume():
    return _do_control('resume')


@control_bp.post('/reset')
@jwt_required()
def reset():
    return _do_control('reset')
