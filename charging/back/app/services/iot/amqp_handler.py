"""
华为云 IoTDA AMQP 1.0 应用侧接入
鉴权规范（官方示例）：
  username = "accessKey={ak}|timestamp={ts_ms}|instanceId={instance_id}"
  password = access_code（原始字符串，不做 HMAC）
  URL 仅含基础地址，账号密码通过 connect() 的 user/password 参数传入
"""
import json
import threading
import time
import os

from proton import SSLDomain
from proton.handlers import MessagingHandler
from proton.reactor import Container


class _IoTDAHandler(MessagingHandler):

    def __init__(self, app):
        super().__init__()
        self._app = app
        cfg = app.config
        self._access_key  = cfg['HUAWEI_IOT_AMQP_ACCESS_KEY']
        self._access_code = cfg['HUAWEI_IOT_AMQP_ACCESS_CODE']
        self._host        = cfg['HUAWEI_IOT_AMQP_HOST']
        self._port        = int(cfg.get('HUAWEI_IOT_AMQP_PORT', 5671))
        self._queue       = cfg.get('HUAWEI_IOT_AMQP_QUEUE', 'DefaultQueue')
        self._instance_id = os.getenv('HUAWEI_IOT_INSTANCE_ID', '')

    def on_start(self, event):
        timestamp = str(int(time.time() * 1000))
        user_name = f"accessKey={self._access_key}|timestamp={timestamp}|instanceId={self._instance_id}"
        pass_word = self._access_code

        url = f"amqps://{self._host}:{self._port}"

        ssl_domain = SSLDomain(SSLDomain.MODE_CLIENT)
        ssl_domain.set_peer_authentication(SSLDomain.ANONYMOUS_PEER)

        print(f'[AMQP] 正在连接 {self._host}:{self._port}，队列: {self._queue}')

        self.conn = event.container.connect(
            url,
            user=user_name,
            password=pass_word,
            heartbeat=60,
            ssl_domain=ssl_domain,
            reconnect=False,
        )
        event.container.create_receiver(self.conn, self._queue)

    def on_connection_opened(self, event):
        print('[AMQP] 已连接华为云 IoTDA')

    def on_message(self, event):
        print(f'[AMQP] *** 收到消息 subject={getattr(event.message, "subject", None)} ***')
        event.delivery.update(event.delivery.ACCEPTED)
        event.delivery.settle()

        with self._app.app_context():
            try:
                body = event.message.body
                print(f'[AMQP] 原始body类型={type(body).__name__}, 内容={str(body)[:200]}')
                if isinstance(body, (bytes, bytearray)):
                    body = body.decode('utf-8')
                payload = json.loads(body) if isinstance(body, str) else body
                print(f'[AMQP] payload keys={list(payload.keys()) if isinstance(payload, dict) else type(payload)}')
                print(f'[AMQP] 完整payload={json.dumps(payload, ensure_ascii=False)[:500]}')
                self._dispatch(event.message, payload)
            except Exception as e:
                import traceback
                print(f'[AMQP] 消息处理异常: {e}')
                traceback.print_exc()

    def _dispatch(self, msg, payload):
        resource = payload.get('resource', '')
        event    = payload.get('event', '')

        if resource == 'device.property' and event == 'report':
            self._handle_properties_report(payload)
        elif resource == 'device.status.online' or (resource == 'device.status' and event == 'online'):
            self._handle_device_status_change(payload, 'online')
        elif resource == 'device.status.offline' or (resource == 'device.status' and event == 'offline'):
            self._handle_device_status_change(payload, 'offline')
        elif resource == 'device.status' and event == 'update':
            # 华为云 IoTDA 设备状态变更事件，状态值在 body.status 里
            self._handle_device_status_update(payload)
        elif resource == 'device.message':
            self._handle_device_message(payload)
        elif resource == 'command.response' or (resource == 'command' and event in ('response', 'update')):
            # 华为云 IoTDA 命令响应，resource=command.response 或 resource=command, event=response
            self._handle_command_response(payload)
        else:
            # 兼容旧 notifyType 格式
            subject = getattr(msg, 'subject', None) or payload.get('notifyType', '')
            if subject in ('devicePropertiesReport', 'device.property'):
                self._handle_properties_report(payload)
            elif subject in ('device.message', 'deviceMessage'):
                self._handle_device_message(payload)
            elif subject in ('command.response', 'commandResponse', 'deviceCommandResponse'):
                self._handle_command_response(payload)
            elif subject == 'device.status.online':
                self._handle_device_status_change(payload, 'online')
            elif subject == 'device.status.offline':
                self._handle_device_status_change(payload, 'offline')
            elif subject == 'device.status.update':
                self._handle_device_status_update(payload)
            else:
                print(f'[AMQP] 收到未知类型的消息: subject={subject}, resource={resource}, event={event}')

    def _handle_properties_report(self, payload):
        notify_data = payload.get('notify_data', {})
        header      = notify_data.get('header', {})
        body        = notify_data.get('body', {})
        
        device_id   = header.get('device_id') or payload.get('deviceId') or payload.get('device_id')
        if not device_id:
            print(f'[AMQP] 警告: 无法从消息中获取 device_id. Payload keys: {list(payload.keys())}')
            return

        # 华为云可能会把 services 放在 body 里，也可能直接在 notify_data 里
        services = body.get('services') or notify_data.get('services') or payload.get('services') or []
        
        merged = {}
        # 如果有上报时间，记录下来
        if header.get('event_time'):
            try:
                # 华为云 event_time 格式通常是 20230327T063031Z
                t = header.get('event_time')
                from datetime import datetime
                dt = datetime.strptime(t, '%Y%m%dT%H%M%SZ')
                merged['timestamp'] = int(dt.timestamp())
            except:
                pass

        for svc in services:
            props = svc.get('properties', {})
            if props:
                merged.update(props)

        # 检查是否只有 heartbeat_seq（纯心跳包）—— 只刷新 last_seen，不走完整业务逻辑
        is_heartbeat_only = (
            merged
            and set(merged.keys()) == {'heartbeat_seq'}
            and isinstance(merged.get('heartbeat_seq'), (int, float))
        )
        if is_heartbeat_only:
            heartbeat_seq = merged['heartbeat_seq']
            print(f'[AMQP] 收到设备 {device_id} 心跳 heartbeat_seq={heartbeat_seq}，仅刷新 last_seen')
            try:
                from app.utils.redis_client import redis_client
                redis_client.set(f'last_seen:{device_id}', str(int(time.time())), ttl=900)
            except Exception:
                pass
            return

        # 正常属性上报：始终使用服务器接收时间作为 last_seen
        try:
            from app.utils.redis_client import redis_client
            last_seen_ts = int(time.time())
            redis_client.set(f'last_seen:{device_id}', str(last_seen_ts), ttl=900)
        except Exception:
            pass
        
        if merged:
            print(f'[AMQP] 处理设备属性: {device_id}, 字段={list(merged.keys())}')
            from app.services.charging_service import process_device_data
            print(f'[AMQP] 调用 process_device_data, merged={merged}')
            process_device_data(device_id, merged)
        else:
            print(f'[AMQP] 警告: 消息中未找到任何属性. Payload: {json.dumps(payload)[:200]}')

    def _handle_device_message(self, payload):
        device_id = payload.get('deviceId')
        if not device_id:
            return
        content = payload.get('content', {})
        if isinstance(content, str):
            try:
                content = json.loads(content)
            except json.JSONDecodeError:
                return
        # 始终使用服务器接收时间作为 last_seen
        try:
            from app.utils.redis_client import redis_client
            redis_client.set(f'last_seen:{device_id}', str(int(time.time())), ttl=900)
        except Exception:
            pass
        from app.services.charging_service import process_device_data
        process_device_data(device_id, content)

    def _handle_command_response(self, payload):
        """
        处理设备命令响应。
        华为云 IoTDA AMQP 命令响应消息结构：
        {
          "resource": "command.response",
          "event": "update",
          "notify_data": {
            "header": {
              "device_id": "...",
              "request_id": "...",   // 也在这里
            },
            "body": {
              "result_code": 0,
              "response_name": "cutoff",
              "paras": { ... }
            }
          }
        }
        兼容旧格式（requestId 直接在顶层）
        """
        # 优先从 notify_data.header 解析 request_id
        notify_data = payload.get('notify_data') or {}
        header = notify_data.get('header') or {}
        body = notify_data.get('body') or {}

        request_id = (
            header.get('request_id')
            or payload.get('requestId')
            or payload.get('request_id')
        )
        if not request_id:
            print(f'[AMQP] _handle_command_response: 缺少 request_id, payload={str(payload)[:200]}')
            return

        # 构造统一的 response_payload 传给 control_service
        response_payload = dict(payload)
        response_payload['request_id'] = request_id

        # 优先从 body 获取 result_code
        result_code = body.get('result_code')
        if result_code is None:
            result_code = payload.get('result_code', 0)
        response_payload['result_code'] = result_code

        print(f'[AMQP] 收到命令响应: request_id={request_id}, result_code={result_code}, '
              f'device_id={header.get("device_id", "unknown")}')

        from app.services.control_service import handle_command_response
        handle_command_response(request_id, response_payload)

    def _handle_device_status_change(self, payload, target_status):
        """
        处理设备上下线事件（device.status.online / device.status.offline）
        设备插电时立刻更新数据库状态并推 WebSocket，无需等待下次属性上报。
        """
        device_id = (payload.get('deviceId')
                     or payload.get('device_id')
                     or (payload.get('header') or {}).get('device_id'))
        if not device_id:
            print(f'[AMQP] 设备状态变更事件缺少 device_id, payload={payload}')
            return

        # 强制刷新 last_seen（设备在平台上已注册，必然在线）
        try:
            from app.utils.redis_client import redis_client
            redis_client.set(f'last_seen:{device_id}', str(int(time.time())), ttl=900)
        except Exception:
            pass

        # 调用 device.py 中的统一同步函数（复用云端状态映射逻辑）
        try:
            from app.api.v1.device import sync_device_cloud_status
            changed = sync_device_cloud_status(device_id, target_status.upper())
            if changed:
                print(f'[AMQP] 设备 {device_id} 状态已更新为 {target_status}')
                # 设备上线时，检查是否有 pending 命令需要重发
                if target_status == 'online':
                    _retry_pending_command_online(device_id)
        except Exception as e:
            print(f'[AMQP] sync_device_cloud_status 失败: {e}')
            import traceback
            traceback.print_exc()

    def _handle_device_status_update(self, payload):
        """
        处理华为云 IoTDA 设备状态变更事件（resource=device.status, event=update）
        状态值在 notify_data.body.status 里，取值 ONLINE / OFFLINE / ABNORMAL 等
        """
        notify_data = payload.get('notify_data') or {}
        header = notify_data.get('header') or {}
        body = notify_data.get('body') or {}

        device_id = header.get('device_id')
        if not device_id:
            print(f'[AMQP] _handle_device_status_update 缺少 device_id, payload={payload}')
            return

        cloud_status = body.get('status')  # ONLINE / OFFLINE / ABNORMAL
        if not cloud_status:
            print(f'[AMQP] _handle_device_status_update 缺少 status, device_id={device_id}')
            return

        print(f'[AMQP] 收到设备状态更新: {device_id} -> {cloud_status}')

        # 强制刷新 last_seen
        try:
            from app.utils.redis_client import redis_client
            redis_client.set(f'last_seen:{device_id}', str(int(time.time())), ttl=900)
        except Exception:
            pass

        # 复用云端状态映射逻辑更新 DB + 推送 WebSocket
        try:
            from app.services.iot.mqtt_handler import map_cloud_status_to_device_status
            new_status = map_cloud_status_to_device_status(cloud_status)
            if new_status:
                from app.api.v1.device import sync_device_cloud_status
                changed = sync_device_cloud_status(device_id, cloud_status)
                if changed:
                    print(f'[AMQP] 设备 {device_id} 状态已更新为 {new_status}')
                    # 设备上线时，检查是否有 pending 命令需要重发
                    if cloud_status == 'ONLINE':
                        _retry_pending_command_online(device_id)
        except Exception as e:
            print(f'[AMQP] _handle_device_status_update 处理失败: {e}')
            import traceback
            traceback.print_exc()

    def on_disconnected(self, event):
        cond = None
        if event.transport:
            cond = event.transport.condition
        if cond:
            print(f'[AMQP] 连接断开，原因: {cond.name} - {cond.description}')
        else:
            print('[AMQP] 连接断开（无错误信息，可能是网络超时或服务端主动关闭）')

    def on_transport_error(self, event):
        cond = event.transport.condition
        print(f'[AMQP] 传输层错误: {cond.name if cond else "unknown"} - {cond.description if cond else ""}')

    def on_link_error(self, event):
        cond = event.link.remote_condition
        print(f'[AMQP] Link 错误: {cond.name if cond else "unknown"} - {cond.description if cond else ""}')

    def on_connection_error(self, event):
        cond = event.connection.remote_condition
        print(f'[AMQP] 连接错误: {cond.name if cond else "unknown"} - {cond.description if cond else ""}')


def _retry_pending_command_online(device_id):
    """设备上线时，检查并重发 pending 命令（来自 Redis pending_command:{device_id}）"""
    try:
        from app.utils.redis_client import redis_client
        pending = redis_client.get_json(f'pending_command:{device_id}')
        if not pending:
            return
        request_id = pending.get('request_id', '')
        command_name = pending.get('command', '')
        print(f'[AMQP] 设备 {device_id} 上线，检查 pending 命令: {command_name}, request_id={request_id}')
        if request_id and command_name:
            from app.services.iot.mqtt_handler import publish_command_async
            ok = publish_command_async(device_id, request_id, command_name)
            if ok:
                redis_client.delete(f'pending_command:{device_id}')
                print(f'[AMQP] 设备 {device_id} 上线，pending 命令已重发: {command_name}')
    except Exception as e:
        print(f'[AMQP] _retry_pending_command_online 失败: {e}')


_amqp_started = False


def start_amqp(app):
    global _amqp_started
    if _amqp_started:
        print('[AMQP] 已有消费者在运行，跳过重复启动')
        return
    _amqp_started = True

    def _run():
        while True:
            try:
                Container(_IoTDAHandler(app)).run()
            except Exception as e:
                print(f'[AMQP] 容器异常退出: {e}，5 秒后重启')
            time.sleep(5)

    threading.Thread(target=_run, daemon=True, name='amqp-consumer').start()
