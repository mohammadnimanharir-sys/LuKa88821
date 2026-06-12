"""
设备 API
"""
from datetime import datetime, timedelta
import time
from flask import Blueprint, request, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.utils.jwt_identity import current_user_id
from app.models.user import User
from app.extensions import db
from app.models.device import Device
from app.utils.response import success, error
from app.utils.redis_client import redis_client

device_bp = Blueprint('device', __name__)


from app.models.charging_record import ChargingRecord


def _get_cloud_status(device_id):
    """获取华为云 IoTDA 平台在线状态。

    优先使用 Redis 缓存（持久化，重启后仍有效），
    其次使用内存缓存，最后才调用华为云 API。
    """
    # 1. 先查 Redis 缓存（持久化，不受后端重启影响）
    try:
        cached = redis_client.get_json(f'cloud_status:{device_id}')
        if cached:
            return cached.get('status')
    except Exception:
        pass
    
    # 2. 查内存缓存（60秒）
    try:
        from app.services.iot.mqtt_handler import _DEVICE_STATUS_MEM_CACHE
        import time as _time
        cached_mem = _DEVICE_STATUS_MEM_CACHE.get(device_id)
        if cached_mem and (_time.time() - cached_mem['ts']) < 60:
            return cached_mem['status']
    except Exception:
        pass
    
    # 3. 调用华为云 API（最慢，放最后）
    try:
        from app.services.iot.mqtt_handler import query_device_cloud_status
        status = query_device_cloud_status(device_id)
        # 缓存到 Redis（5分钟）
        if status:
            try:
                redis_client.set_json(f'cloud_status:{device_id}', {'status': status}, ttl=300)
            except Exception:
                pass
        return status
    except Exception:
        return None


def _get_last_seen_ts_seconds(device):
    ts = None
    try:
        raw = redis_client.get(f'last_seen:{device.device_id}')
        if raw:
            ts = int(float(raw))
    except Exception:
        ts = None

    try:
        frame = redis_client.get_json(f'realtime:{device.device_id}') or {}
        frame_ts = frame.get('timestamp')
        if frame_ts:
            frame_ts = int(float(frame_ts))
            if frame_ts > 1e11:
                frame_ts = int(frame_ts // 1000)
            ts = max(ts or 0, frame_ts)
    except Exception:
        pass

    try:
        if device.last_online:
            last_online = device.last_online.replace(tzinfo=None)
            ts = max(ts or 0, int(last_online.timestamp()))
    except Exception:
        pass

    return ts


def _finalize_offline_side_effects(device):
    """
    设备离线时，只中断充电记录（设备断电=充电结束）。
    不再用云端状态覆盖本地正在充电的状态。
    """
    if device.status != 'offline':
        return False

    ongoing_records = ChargingRecord.query.filter_by(device_id=device.id, status='ongoing').all()
    if not ongoing_records:
        return False

    for r in ongoing_records:
        r.status = 'completed'
        r.end_time = device.last_online or datetime.now()
        if r.start_time and r.end_time:
            try:
                r.duration = int((r.end_time.replace(tzinfo=None) - r.start_time.replace(tzinfo=None)).total_seconds())
            except Exception:
                pass

    try:
        from app.services.charging_service import _update_battery_stats_on_completion
        _update_battery_stats_on_completion(device.id)
    except Exception:
        pass

    return True


def sync_device_cloud_status(device_id_str, cloud_status_str):
    """
    由 AMQP handler 调用（device.status.online / device.status.offline 事件）。
    根据华为云平台推送的设备状态，直接更新数据库并推 WebSocket。

    注意：此函数不查询华为云 REST API，仅处理平台主动推送的事件。
    返回 True 表示状态有变化并已提交，False 表示无变化。
    """
    from app.services.iot.mqtt_handler import map_cloud_status_to_device_status

    device = Device.query.filter_by(device_id=device_id_str).first()
    if not device:
        print(f'[device] sync_device_cloud_status: 设备 {device_id_str} 不存在，跳过')
        return False

    new_status = map_cloud_status_to_device_status(cloud_status_str)
    if not new_status:
        return False

    if device.status == new_status:
        return False

    device.status = new_status
    device.last_online = datetime.now()

    if new_status == 'offline':
        _finalize_offline_side_effects(device)
        # 清除 cloud_status 缓存，避免旧的 ONLINE 缓存（5分钟 TTL）拦截后续状态查询
        try:
            redis_client.delete(f'cloud_status:{device_id_str}')
        except Exception:
            pass
        # 同步更新 Redis realtime frame 的 status，避免轮询时用旧状态覆盖 DB
        try:
            frame = redis_client.get_json(f'realtime:{device_id_str}') or {}
            data = dict(frame.get('data') or {})
            data['status'] = 'offline'
            frame['data'] = data
            frame['timestamp'] = int(time.time())
            redis_client.set_json(f'realtime:{device_id_str}', frame, ttl=300)
        except Exception:
            pass

    db.session.commit()

    # 推 WebSocket 状态变更通知（让前端立刻更新界面）
    try:
        from app.websocket.realtime import push_status_change
        push_status_change(device_id_str, new_status)
        print(f'[device] WebSocket 已推送 status_change: {device_id_str} -> {new_status}')
    except Exception as e:
        print(f'[device] WebSocket 推送失败: {e}')

    return True


def _get_realtime_frame(device_id):
    data = redis_client.get_json(f'realtime:{device_id}')
    if not isinstance(data, dict):
        return None, None
    ts = data.get('timestamp')
    if ts is None:
        return data, None
    try:
        ts = int(float(ts))
        if ts > 1e11:
            ts = int(ts // 1000)
    except Exception:
        ts = None
    return data, ts


def _infer_local_status(device):
    """
    推断设备本地状态。
    注意：必须结合 last_seen 时间来判断，不能仅依赖 ongoing 记录。
    """
    import time as _time
    
    frame, _ = _get_realtime_frame(device.device_id)
    if isinstance(frame, dict):
        status = (frame.get('data') or {}).get('status')
        if status in ('online', 'offline', 'charging', 'fault'):
            return status
    
    # 获取最后活跃时间
    last_seen = _get_last_seen_ts_seconds(device)
    now_ts = int(_time.time())
    
    # 获取进行中的充电记录
    ongoing = ChargingRecord.query.filter_by(device_id=device.id, status='ongoing').first()
    
    # 关键修复：如果设备超过 5 分钟无活跃数据，即使有 ongoing 记录也应判为离线
    if ongoing and last_seen and (now_ts - last_seen) > 300:
        print(f"[device] 设备 {device.device_id} 有 ongoing 记录但已失联 {now_ts - last_seen} 秒，判为离线")
        ongoing.status = 'completed'
        ongoing.end_time = datetime.fromtimestamp(last_seen or now_ts)
        if ongoing.start_time and ongoing.end_time:
            try:
                ongoing.duration = int((ongoing.end_time.replace(tzinfo=None) - ongoing.start_time.replace(tzinfo=None)).total_seconds())
            except Exception:
                pass
        return 'offline'
    
    return 'charging' if ongoing else 'online'


def _apply_local_status(device):
    """
    快速应用本地状态（不调用华为云API）
    基于 Redis last_seen 和本地数据库判断设备状态
    用于设备列表API快速响应
    """
    import time as _time
    
    now_ts = int(_time.time())
    last_seen = _get_last_seen_ts_seconds(device)
    
    # 如果 5 分钟内有活跃数据，设备一定在线
    if last_seen and (now_ts - last_seen) < 300:
        local_status = _infer_local_status(device)
        if device.status != local_status:
            device.status = local_status
            return True
        return False
    
    # 如果超过 5 分钟没活跃数据，检查数据库中的状态是否已经是离线
    if device.status != 'offline':
        # 如果有进行中的充电记录，检查开始时间
        ongoing = ChargingRecord.query.filter_by(device_id=device.id, status='ongoing').first()
        if ongoing and ongoing.start_time:
            # 充电记录开始超过 5 分钟，标记离线
            try:
                elapsed = (datetime.now().replace(tzinfo=None) - ongoing.start_time.replace(tzinfo=None)).total_seconds()
                if elapsed > 300:
                    device.status = 'offline'
                    _finalize_offline_side_effects(device)
                    return True
            except Exception:
                pass
        else:
            # 没有进行中的充电记录，标记离线
            device.status = 'offline'
            return True
    
    return False


def _apply_cloud_status(device):
    """
    设备状态判定策略（华为云优先，AMQP兜底）：
    1. 同步查询华为云 IoTDA 平台状态（内部 60 秒内存缓存）
    2. 平台在线 → 根据本地数据判断是充电中还是在线
    3. 平台离线/不活跃/冻结 → 直接标记离线
    4. 查询失败（超时/异常）→ 用 AMQP 实时数据兜底，不降级为离线
    """
    from app.services.iot.mqtt_handler import map_cloud_status_to_device_status

    cloud_status = _get_cloud_status(device.device_id)

    if not cloud_status:
        # 华为云查询失败（API超时/网络不通）
        now_ts = int(time.time())
        last_seen = _get_last_seen_ts_seconds(device)
        if last_seen and (now_ts - last_seen) < 120:
            # 120秒内收到过AMQP数据，设备一定在线
            local_status = _infer_local_status(device)
            if device.status != local_status:
                device.status = local_status
                return True
            return False
    # 超过120秒没收到数据且华为云也查不到
    # 如果有进行中的充电记录，检查记录开始时间
    ongoing = ChargingRecord.query.filter_by(device_id=device.id, status='ongoing').first()
    if ongoing:
        # 如果充电记录已开始超过 5 分钟，且 last_seen 已过期，强制标记离线
        if not last_seen or (now_ts - last_seen) > 300:  # 5 分钟阈值
            print(f'[device] 设备 {device.device_id} 充电记录已开始但设备已失联，强制标记离线')
            device.status = 'offline'
            _finalize_offline_side_effects(device)
            return True
        return False
    
    # 没有充电记录且长时间无数据 → 判离线
    if device.status != 'offline':
        device.status = 'offline'
        return True
    return False

    cloud = str(cloud_status).upper()

    # 平台在线 → 设备已通电，根据本地数据细化状态
    if cloud == 'ONLINE':
        local_status = _infer_local_status(device)
        if device.status != local_status:
            device.status = local_status
            return True
        return False

    # 平台离线/不活跃/冻结 → 设备已断电
    new_status = map_cloud_status_to_device_status(cloud)
    if new_status and device.status != new_status:
        device.status = new_status
        return True

    return _finalize_offline_side_effects(device)


@device_bp.get('')
@jwt_required()
def list_devices():
    """
    获取设备列表（优化版：快速响应）
    1. 先从Redis获取本地状态，快速返回
    2. 后台异步更新华为云状态
    """
    user_id = current_user_id()
    jwt_identity = get_jwt_identity()
    user = User.query.get(user_id)

    if user and user.role == 'property':
        devices = Device.query.all()
    else:
        devices = Device.query.filter_by(owner_id=user_id).all()

    # 优化：先快速应用本地状态（不调用华为云API）
    changed = False
    for d in devices:
        changed = _apply_local_status(d) or changed
    
    if changed:
        db.session.commit()
    
    # 立即返回（用户不需要等待华为云API）
    return success([d.to_dict() for d in devices])


@device_bp.post('/bind')
@jwt_required()
def bind_device():
    user_id   = current_user_id()
    device_id = (request.json or {}).get('device_id', '').strip()

    if not device_id:
        return error('设备 ID 不能为空')

    device = Device.query.filter_by(device_id=device_id).first()
    if not device:
        return error('设备不存在，请联系物业管理员注册设备')

    if device.owner_id and device.owner_id != user_id:
        return error('该设备已被其他用户绑定')

    device.owner_id  = user_id
    device.bind_time = datetime.now()
    if not device.device_type:
        try:
            enums = getattr(Device.device_type.type, 'enums', None) or []
            device.device_type = enums[0] if enums else 'WS63'
        except Exception:
            device.device_type = 'WS63'
    db.session.commit()

    return success(device.to_dict(), '绑定成功')


@device_bp.delete('/<int:device_db_id>/unbind')
@jwt_required()
def unbind_device(device_db_id):
    user_id = current_user_id()
    jwt_identity = get_jwt_identity()
    user = User.query.get(user_id)
    device  = Device.query.get_or_404(device_db_id)

    if user and user.role != 'property' and device.owner_id != user_id:
        return error('无权操作该设备', 403, 403)

    device.owner_id  = None
    device.bind_time = None
    db.session.commit()

    return success(message='解绑成功')


@device_bp.get('/<int:device_db_id>')
@jwt_required()
def get_device(device_db_id):
    """
    获取设备详情（优化版：快速响应）
    1. 先从Redis获取本地状态，快速返回
    2. 后台异步同步华为云状态
    """
    user_id = current_user_id()
    jwt_identity = get_jwt_identity()
    user = User.query.get(user_id)
    device  = Device.query.get_or_404(device_db_id)

    if user and user.role != 'property' and device.owner_id != user_id:
        return error('无权访问该设备', 403, 403)

    # 优化：先快速应用本地状态（不调用华为云API）
    changed = _apply_local_status(device)
    if changed:
        db.session.commit()

    return success(device.to_dict())


@device_bp.put('/<int:device_db_id>')
@jwt_required()
def update_device(device_db_id):
    user_id = current_user_id()
    jwt_identity = get_jwt_identity()
    user = User.query.get(user_id)
    device = Device.query.get_or_404(device_db_id)

    if user and user.role != 'property' and device.owner_id != user_id:
        return error('无权操作该设备', 403, 403)

    payload = request.json or {}

    if 'device_name' in payload:
        name = payload.get('device_name')
        name = str(name).strip() if name is not None else ''
        device.device_name = name or None

    if 'location' in payload:
        loc = payload.get('location')
        loc = str(loc).strip() if loc is not None else ''
        device.location = loc or None

    if 'community_id' in payload:
        cid = payload.get('community_id')
        if cid in (None, ''):
            device.community_id = None
        else:
            try:
                device.community_id = int(cid)
            except Exception:
                return error('community_id 必须是整数')

    if 'device_type' in payload:
        dtype = payload.get('device_type')
        dtype = str(dtype).strip() if dtype is not None else ''
        if dtype:
            try:
                allowed = set(getattr(Device.device_type.type, 'enums', None) or [])
            except Exception:
                allowed = set()
            if allowed and dtype not in allowed:
                return error('device_type 不合法')
            device.device_type = dtype

    if not device.device_type:
        try:
            enums = getattr(Device.device_type.type, 'enums', None) or []
            device.device_type = enums[0] if enums else 'WS63'
        except Exception:
            device.device_type = 'WS63'

    db.session.commit()
    return success(device.to_dict(), '更新成功')


@device_bp.get('/<int:device_db_id>/realtime')
@jwt_required()
def get_realtime(device_db_id):
    """
    获取设备实时数据（优化版：快速响应）
    1. 先从Redis获取本地状态，快速返回
    2. 后台异步同步华为云状态
    """
    user_id = current_user_id()
    jwt_identity = get_jwt_identity()
    user = User.query.get(user_id)
    device  = Device.query.get_or_404(device_db_id)

    if user and user.role != 'property' and device.owner_id != user_id:
        return error('无权访问该设备', 403, 403)

    # 优化：先快速应用本地状态（不调用华为云API）
    changed = _apply_local_status(device)
    if changed:
        db.session.commit()

    timeout_seconds = int(current_app.config.get('DEVICE_OFFLINE_TIMEOUT_SECONDS') or 0)
    frame, frame_ts = _get_realtime_frame(device.device_id)
    if frame and frame_ts and timeout_seconds > 0:
        now_ts = int(time.time())
        if (now_ts - int(frame_ts)) <= max(5, timeout_seconds):
            status = ((frame.get('data') or {}).get('status') if isinstance(frame, dict) else None)
            # DB 已是 offline 时不再用 Redis 旧数据覆盖（离线时 frame 不会更新）
            if status in ('online', 'offline', 'charging', 'fault') and device.status != status and device.status != 'offline':
                device.status = status
                db.session.commit()
            patched = dict(frame)
            patched_data = dict((patched.get('data') or {}))
            patched_data['status'] = device.status
            patched['data'] = patched_data
            return success(patched)

    if device.status == 'offline':
        data = frame or redis_client.get_json(f'realtime:{device.device_id}')
        if data:
            patched = dict(data)
            patched_data = dict((patched.get('data') or {}))
            patched_data['status'] = device.status
            patched['data'] = patched_data
            return success(patched, '设备离线')
        return success({
            'type': 'realtime_data',
            'device_id': device.device_id,
            'timestamp': int(time.time()),
            'data': {
                'status': device.status
            }
        }, '设备离线')

    cloud_status = _get_cloud_status(device.device_id)

    if cloud_status and str(cloud_status).upper() != 'ONLINE':
        from app.services.iot.mqtt_handler import map_cloud_status_to_device_status
        new_status = map_cloud_status_to_device_status(cloud_status)
        if new_status and device.status != new_status:
            device.status = new_status
            db.session.commit()

        data = frame or redis_client.get_json(f'realtime:{device.device_id}')
        if data:
            patched = dict(data)
            patched_data = dict((patched.get('data') or {}))
            patched_data['status'] = device.status
            patched['data'] = patched_data
            return success(patched, '设备离线' if device.status == 'offline' else '设备异常')
        return success({
            'type': 'realtime_data',
            'device_id': device.device_id,
            'timestamp': int(time.time()),
            'data': {
                'status': device.status
            }
        }, '设备离线' if device.status == 'offline' else '设备异常')

    # 从 Redis 读取最新实时数据
    data = frame or redis_client.get_json(f'realtime:{device.device_id}')
    if not data:
        return success({
            'type': 'realtime_data',
            'device_id': device.device_id,
            'timestamp': int(time.time()),
            'data': {
                'status': device.status
            }
        }, '暂无实时数据')

    patched = dict(data)
    patched_data = dict((patched.get('data') or {}))

    # 【关键优化】优先使用 Redis 中的 status（已被乐观更新或 AMQP 属性上报同步）
    # 而不是强制覆盖为数据库旧值，避免控制指令下发后状态延迟 10-15 秒才刷新
    redis_status = patched_data.get('status')
    if redis_status in ('online', 'offline', 'charging', 'fault'):
        # Redis 有有效状态值 → 信任它（乐观更新或属性上报已将其更新为最新值）
        # 仅当设备明确离线超过 5 分钟时才用 DB 的 offline 覆盖
        if device.status == 'offline' and redis_status != 'offline':
            # DB 标记离线但 Redis 还有活跃数据：检查最后上报时间
            last_seen = data.get('timestamp') or data.get('data', {}).get('timestamp')
            now_ts = int(time.time())
            if last_seen and (now_ts - int(last_seen)) > 300:
                # 超过5分钟没收到数据，确认离线
                patched_data['status'] = 'offline'
            else:
                # 5分钟内有数据，保持Redis状态
                pass
        else:
            # Redis 状态与 DB 一致或 DB 更严格（如 fault），保持 Redis 值
            pass
    else:
        # Redis 中无有效状态，fallback 到数据库
        patched_data['status'] = device.status

    patched['data'] = patched_data
    return success(patched)


@device_bp.get('/<int:device_db_id>/realtime/history')
@jwt_required()
def get_realtime_history(device_db_id):
    """
    获取设备实时数据历史（用于图表初始化）
    返回该设备当前进行中充电记录的最新 N 个数据点
    """
    user_id = current_user_id()
    user = User.query.get(user_id)
    device = Device.query.get_or_404(device_db_id)

    if user and user.role != 'property' and device.owner_id != user_id:
        return error('无权访问该设备', 403, 403)

    # 获取进行中的充电记录
    record = ChargingRecord.query.filter_by(device_id=device_db_id, status='ongoing').first()
    if not record:
        return success({
            'timestamps': [],
            'voltage': [],
            'current': [],
            'temperature': []
        }, '当前无进行中的充电')

    # 获取最新的 N 个数据点
    limit = int(request.args.get('limit', 10))

    from app.models.charging_record import ChargingData
    data_points = ChargingData.query.filter_by(record_id=record.id).order_by(
        ChargingData.timestamp.desc()
    ).limit(limit).all()

    # 反转为时间正序
    data_points.reverse()

    result = {
        'timestamps': [],
        'voltage': [],
        'current': [],
        'power': [],
        'temperature': [],
        'dynamic_resistance': [],
        'temp_rise_rate': [],
        'ripple_ratio': [],
    }

    for idx, dp in enumerate(data_points):
        # 设备 timestamp 不可靠（可能是相对时间或异常值），统一用当前时间回推
        # N 个数据点均匀分布在最近的时间窗口内，确保时间轴单调递增且合理
        ts = datetime.now() - timedelta(seconds=(len(data_points) - idx) * 10)
        label = ts.strftime('%H:%M:%S')
        result['timestamps'].append(label)
        result['voltage'].append(dp.voltage)
        result['current'].append(dp.current)
        result['temperature'].append(dp.battery_temp_ear)
        # 计算功率：如果没有 power 字段则根据电压电流计算
        if dp.power is not None:
            result['power'].append(dp.power)
        elif dp.voltage is not None and dp.current is not None:
            try:
                result['power'].append(round(dp.voltage * dp.current, 2))
            except Exception:
                result['power'].append(None)
        else:
            result['power'].append(None)
        # 风险特征字段
        result['dynamic_resistance'].append(dp.dynamic_resistance)
        result['temp_rise_rate'].append(dp.temp_rise_rate)
        result['ripple_ratio'].append(dp.ripple_ratio)

    return success(result)


@device_bp.post('/inject')
def inject_test_data():
    """开发测试用：直接注入设备数据，绕过 AMQP"""
    import os
    if os.environ.get('FLASK_ENV') == 'production':
        return error('仅开发环境可用', 403, 403)
    data      = request.json or {}
    device_id = data.get('device_id')
    payload   = data.get('payload', {})
    if not device_id:
        return error('缺少 device_id')
    from app.services.charging_service import process_device_data
    process_device_data(device_id, payload)
    return success(message='注入成功')
