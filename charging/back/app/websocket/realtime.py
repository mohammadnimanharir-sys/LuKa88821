"""
WebSocket 实时数据推送
使用 Flask-SocketIO，按 device_id 分 room 推送
"""
from flask_socketio import join_room, leave_room, emit
from flask_jwt_extended import decode_token
from app.extensions import socketio


@socketio.on('connect')
def on_connect():
    """客户端连接时验证 Token 并加入设备 room"""
    from flask import request, current_app
    import urllib.parse

    # 多种方式尝试读取 token
    token = request.args.get('token', '')

    # 方式2：从 Authorization Header 读（和 axios 拦截器保持一致）
    if not token:
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]

    # 方式3：从 QUERY_STRING 环境变量解析（防止代理丢失 query）
    if not token:
        qs = request.environ.get('QUERY_STRING', '')
        if qs:
            params = urllib.parse.parse_qs(qs)
            token_list = params.get('token')
            if token_list:
                token = token_list[0]

    device_id = request.args.get('device_id', '')

    print(f'[WS] connect: token_prefix={str(token)[:15] if token else "NONE"}, device_id={device_id}, args={dict(request.args)}')

    if not token:
        print('[WS] connect rejected: no token')
        return False

    try:
        decoded = decode_token(token)
        sub_val = decoded.get('sub')
        user_id = int(sub_val) if sub_val is not None else None
        print(f'[WS] token decoded: sub={sub_val}(type={type(sub_val).__name__}), user_id={user_id}')
    except Exception as e:
        print(f'[WS] connect rejected: decode_token failed: {e}, token_prefix={str(token)[:20]}')
        return False

    # __global__ 用于设备列表页的全剧状态监听，不验证设备所有权
    if device_id == '__global__':
        join_room('global:status')
        emit('connected', {'scope': 'global'})
        print(f'[WS] 用户 {user_id} 加入 global:status')
        return

    if not device_id:
        print('[WS] connect rejected: no device_id')
        return False

    # 验证用户是否有权限访问该设备
    from app.models.device import Device
    device = Device.query.filter_by(device_id=device_id).first()
    if not device:
        print(f'[WS] connect rejected: device not found: {device_id}')
        return False

    # 读取用户角色，property 用户可访问所有设备（与 HTTP API 保持一致）
    try:
        from app.models.user import User
        user_record = User.query.get(user_id)
        user_role = user_record.role if user_record else None
        print(f'[WS] user_role check: user_id={user_id}, role={user_role}, owner_id={device.owner_id}')
    except Exception as e:
        print(f'[WS] user_role lookup failed: {e}')
        user_role = None

    is_property = user_role == 'property'

    # 类型安全比较：owner_id 和 user_id 都转为 int 再比
    owner_id_val = int(device.owner_id) if device.owner_id is not None else None
    user_id_val = int(user_id) if user_id is not None else None
    print(f'[WS] device check: device_id={device_id}, owner_id={owner_id_val}(db_type={type(device.owner_id).__name__}), user_id={user_id_val}(type={type(user_id).__name__}), is_property={is_property}')

    if not is_property and owner_id_val != user_id_val:
        print(f'[WS] connect rejected: owner mismatch. device.owner_id={owner_id_val}, user_id={user_id_val}')
        return False

    join_room(f'device:{device_id}')
    emit('connected', {'device_id': device_id})
    try:
        from app.utils.redis_client import redis_client
        frame = redis_client.get_json(f'realtime:{device_id}')
        if frame:
            emit('realtime_data', frame)
    except Exception:
        pass
    print(f'[WS] 用户 {user_id} 加入 device:{device_id} (连接成功)')


@socketio.on('disconnect')
def on_disconnect():
    print('[WS] 客户端断开')


@socketio.on('ping')
def on_ping():
    emit('pong', {'ts': __import__('time').time()})


def push_realtime_data(device_id, data):
    """
    向指定设备 room 推送实时数据
    由 charging_service 调用
    """
    socketio.emit('realtime_data', data, room=f'device:{device_id}')


def push_status_change(device_id, status):
    """
    推送设备状态变更，同时发往：
    1. device:{device_id} room（详情页监听）
    2. global:status room（列表页 / Dashboard 监听）
    """
    payload = {
        'device_id': device_id,
        'status': status,
        'timestamp': int(__import__('time').time()),
    }
    socketio.emit('status_change', payload, room=f'device:{device_id}')
    socketio.emit('status_change', payload, room='global:status')


def push_command_result(device_id, command, request_id, success, result_code=0):
    """
    推送命令执行结果给前端（App 下发指令后，设备回复后触发）。
    发往 device:{device_id} room，让控制页面实时感知指令是否执行成功。

    event: 'command_result'
    payload:
      {
        "device_id": "...",
        "command": "cutoff",
        "request_id": "...",
        "success": true/false,
        "result_code": 0,
        "timestamp": 1234567890
      }
    """
    payload = {
        'device_id': device_id,
        'command': command,
        'request_id': request_id,
        'success': success,
        'result_code': result_code,
        'timestamp': int(__import__('time').time()),
    }
    room = f'device:{device_id}'
    # 调试：检查 room 中的客户端数量
    try:
        from app.extensions import socketio
        rooms_info = socketio.server.manager.rooms.get(socketio.request.sid, set()) if hasattr(socketio, 'request') and socketio.request else {}
        # 兼容 eventlet 环境的 room 查询
        clients_in_room = len(socketio.server.manager.get_room_members(room)) if hasattr(socketio.server.manager, 'get_room_members') else 'unknown'
    except Exception as e:
        clients_in_room = f'check_failed:{e}'
    
    socketio.emit('command_result', payload, room=room)
    print(f'[WS] 推送 command_result: device={device_id}, room={room}, clients_in_room={clients_in_room}, command={command}, success={success}, result_code={result_code}')
