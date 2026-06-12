"""
定时任务注册
将清理任务注册到调度器
"""
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime


def _cleanup_stale_devices_impl(app):
    """在 Flask app context 中执行清理任务（供 APScheduler 调用）"""
    with app.app_context():
        _do_cleanup_stale_devices()


def _do_cleanup_stale_devices():
    """
    清理失联设备：
    1. 查找状态为 online/charging/fault 的设备
    2. 检查 Redis 中的 last_seen 时间戳
    3. 如果超过 5 分钟无数据，标记为离线
    4. 结束进行中的充电记录
    5. 推送 WebSocket 通知
    """
    from app.extensions import db
    from app.models.device import Device
    from app.models.charging_record import ChargingRecord
    from app.utils.redis_client import redis_client
    import time as time_module
    from datetime import datetime as dt

    print(f"[{dt.now()}] 开始执行设备清理任务...")

    try:
        # 查找所有非离线设备
        devices = Device.query.filter(Device.status.in_(['online', 'charging', 'fault'])).all()

        if not devices:
            print(f"[{dt.now()}] 无需清理的设备")
            return

        print(f"[{dt.now()}] 检查 {len(devices)} 个非离线设备")

        now_ts = int(time_module.time())
        timeout = 300  # 5 分钟 = 300 秒
        cleaned_count = 0

        for device in devices:
            try:
                # 从 Redis 获取最后活跃时间
                last_seen_raw = redis_client.get(f'last_seen:{device.device_id}')
                last_seen_ts = None

                if last_seen_raw:
                    last_seen_ts = int(float(last_seen_raw))

                # 也检查实时数据的时间戳
                try:
                    frame = redis_client.get_json(f'realtime:{device.device_id}') or {}
                    frame_ts = frame.get('timestamp')
                    if frame_ts:
                        frame_ts = int(float(frame_ts))
                        if frame_ts > 1e11:  # 毫秒转秒
                            frame_ts = int(frame_ts // 1000)
                        if last_seen_ts:
                            last_seen_ts = max(last_seen_ts, frame_ts)
                        else:
                            last_seen_ts = frame_ts
                except Exception:
                    pass

                # 判断是否需要标记离线
                should_offline = False
                if not last_seen_ts:
                    # 完全没有活跃记录，且设备状态不是离线
                    should_offline = True
                    print(f"  - 设备 {device.device_id} 无活跃记录，标记离线")
                elif (now_ts - last_seen_ts) > timeout:
                    should_offline = True
                    print(f"  - 设备 {device.device_id} 已失联 {now_ts - last_seen_ts} 秒，标记离线")

                if should_offline:
                    # 结束进行中的充电记录
                    ongoing_records = ChargingRecord.query.filter_by(
                        device_id=device.id,
                        status='ongoing'
                    ).all()

                    for record in ongoing_records:
                        record.status = 'completed'
                        record.end_time = dt.fromtimestamp(last_seen_ts or now_ts)
                        if record.start_time and record.end_time:
                            try:
                                record.duration = int((record.end_time.replace(tzinfo=None) -
                                                      record.start_time.replace(tzinfo=None)).total_seconds())
                            except Exception:
                                pass
                        print(f"    ↳ 结束充电记录 ID={record.id}")

                    # 更新设备状态
                    old_status = device.status
                    device.status = 'offline'
                    device.last_online = dt.fromtimestamp(last_seen_ts or now_ts)

                    # 推送 WebSocket 通知
                    try:
                        from app.websocket.realtime import push_status_change
                        push_status_change(device.device_id, 'offline')
                        print(f"    ✓ WebSocket 推送: {device.device_id} -> offline")
                    except Exception as e:
                        print(f"    ✗ WebSocket 推送失败: {e}")

                    cleaned_count += 1
                    print(f"  ✓ 设备 {device.device_id} 状态已更新: {old_status} -> offline")

            except Exception as e:
                print(f"  ✗ 处理设备 {device.device_id} 时出错: {e}")
                continue

        # 提交数据库变更
        if cleaned_count > 0:
            db.session.commit()
            print(f"[{dt.now()}] ✓ 清理完成，共处理 {cleaned_count} 个设备")
        else:
            print(f"[{dt.now()}] 所有设备均在线")

    except Exception as e:
        print(f"[{dt.now()}] ✗ 清理任务执行失败: {e}")
        import traceback
        traceback.print_exc()


def _sync_device_status_impl(app):
    """在 Flask app context 中执行华为云状态同步（供 APScheduler 调用）"""
    with app.app_context():
        _do_sync_device_status()


def _do_sync_device_status():
    """
    从华为云 IoTDA 同步设备状态（补充机制）
    对于 AMQP 事件可能丢失的情况，定期主动查询华为云 API
    并更新 Redis 缓存，确保后端重启后能快速获取状态
    """
    from app.extensions import db
    from app.models.device import Device
    from app.models.charging_record import ChargingRecord
    from app.utils.redis_client import redis_client
    from app.services.iot.mqtt_handler import query_device_cloud_status, map_cloud_status_to_device_status
    from datetime import datetime as dt

    print(f"[{dt.now()}] 开始从华为云同步设备状态...")

    try:
        devices = Device.query.all()
        sync_count = 0

        for device in devices:
            try:
                cloud_status = query_device_cloud_status(device.device_id)

                if not cloud_status:
                    continue

                # 更新 Redis 缓存（持久化，不受后端重启影响）
                try:
                    redis_client.set_json(f'cloud_status:{device.device_id}',
                                        {'status': cloud_status, 'synced_at': int(dt.now().timestamp())},
                                        ttl=300)
                except Exception:
                    pass

                new_status = map_cloud_status_to_device_status(cloud_status)

                if new_status and device.status != new_status:
                    old_status = device.status
                    device.status = new_status

                    if new_status == 'offline':
                        # 结束充电记录
                        ongoing_records = ChargingRecord.query.filter_by(
                            device_id=device.id,
                            status='ongoing'
                        ).all()
                        for record in ongoing_records:
                            record.status = 'completed'
                            record.end_time = dt.now()

                    # 推送 WebSocket 通知
                    try:
                        from app.websocket.realtime import push_status_change
                        push_status_change(device.device_id, new_status)
                    except Exception:
                        pass

                    sync_count += 1
                    print(f"  ✓ 设备 {device.device_id} 状态同步: {old_status} -> {new_status}")

            except Exception as e:
                print(f"  ✗ 同步设备 {device.device_id} 失败: {e}")
                continue

        if sync_count > 0:
            db.session.commit()
            print(f"[{dt.now()}] ✓ 同步完成，共更新 {sync_count} 个设备")
        else:
            print(f"[{dt.now()}] 所有设备状态已是最新")

    except Exception as e:
        print(f"[{dt.now()}] ✗ 同步任务执行失败: {e}")
        import traceback
        traceback.print_exc()


def register_tasks(scheduler, app=None):
    """
    注册定时任务到调度器
    此函数会被 app/__init__.py 调用
    app 参数从调用方传入，用于在任务执行时 push context
    """
    from datetime import datetime as dt

    # 获取 app 实例（优先从参数传入，否则从 current_app）
    if app is None:
        from flask import current_app
        app = current_app._get_current_object()

    # 任务1：每 5 分钟清理一次失联设备（使用包装函数，push app context）
    scheduler.add_job(
        func=_cleanup_stale_devices_impl,
        trigger=IntervalTrigger(minutes=5),
        id='cleanup_stale_devices',
        name='清理失联设备',
        replace_existing=True,
        args=[app],
    )

    # 任务2：每 10 分钟从华为云同步一次设备状态（补充机制）
    scheduler.add_job(
        func=_sync_device_status_impl,
        trigger=IntervalTrigger(minutes=10),
        id='sync_device_status_from_cloud',
        name='从华为云同步设备状态',
        replace_existing=True,
        args=[app],
    )

    print(f"[{dt.now()}] ✓ 定时任务已注册")
    print(f"  - 清理失联设备: 每 5 分钟")
    print(f"  - 同步设备状态: 每 10 分钟")
