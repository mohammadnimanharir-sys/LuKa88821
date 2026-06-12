"""
充电数据处理服务
接收 AMQP 上报数据，存入 Redis 和 MySQL，推送 WebSocket

设备上报格式（经 amqp_handler 合并后的扁平 dict）：
  charging_circuit:          voltage, current, avg_current, power
  battery:                   battery_voltage, battery_temp_ear, battery_temp_surface
  risk_assessment_feature_value: dynamic_resistance, temp_rise_rate, ripple_ratio
  device_status_and_warning: risk_level, relay_status, wifi_status, sle_status, bs21_online
"""
from datetime import datetime, timezone
import time

def _now():
    return datetime.now()

from app.extensions import db
from app.models.device import Device
from app.models.charging_record import ChargingRecord, ChargingData
from app.models.battery import Battery
from app.utils.redis_client import redis_client
from sqlalchemy.exc import IntegrityError


def _normalize_resistance_to_mohm(value):
    if value is None:
        return None
    try:
        v = float(value)
    except Exception:
        return None
    if v <= 0:
        return v
    if v < 5:
        return v * 1000
    return v


def _refresh_battery_avg_resistance_realtime(device_db_id, min_interval_seconds=60):
    key = f'battery:avg_resistance:last_refresh:{device_db_id}'
    now_ts = int(time.time())
    last_ts = redis_client.get(key)
    if last_ts:
        try:
            if now_ts - int(last_ts) < int(min_interval_seconds):
                return
        except Exception:
            pass

    redis_client.set(key, str(now_ts), ttl=int(min_interval_seconds))

    battery = Battery.query.filter_by(device_id=device_db_id).first()
    if not battery:
        return

    from sqlalchemy import func
    avg_res = db.session.query(func.avg(ChargingData.dynamic_resistance)).join(
        ChargingRecord, ChargingData.record_id == ChargingRecord.id
    ).filter(
        ChargingRecord.device_id == device_db_id,
        ChargingData.dynamic_resistance > 0
    ).scalar()

    battery.avg_resistance = round(float(avg_res or 0), 3)
    db.session.commit()


def process_device_data(device_id_str, payload):
    device = Device.query.filter_by(device_id=device_id_str).first()
    if not device:
        try:
            device = Device(device_id=device_id_str)
            device.status = 'online'
            device.last_online = _now()
            db.session.add(device)
            db.session.commit()
            print(f'[charging] 自动注册新设备: {device_id_str}')
        except IntegrityError:
            db.session.rollback()
            device = Device.query.filter_by(device_id=device_id_str).first()
        except Exception as e:
            db.session.rollback()
            print(f'[charging] 自动注册设备失败: {device_id_str}, err={e}')
            return

    print(f'[charging] 收到设备数据 device_id={device_id_str}, owner_id={device.owner_id}, payload keys={list(payload.keys())}')
    print(f'[charging] payload relay_status={payload.get("relay_status")}')

    timestamp = payload.get('timestamp') or int(_now().timestamp())
    # Normalize: if timestamp looks like milliseconds (13 digits), convert to seconds
    if timestamp and timestamp > 1e11:
        timestamp = int(timestamp // 1000)

    # 获取上一次的状态，用于补全分片上报的数据
    last_frame = redis_client.get_json(f'realtime:{device_id_str}') or {}
    last_data = last_frame.get('data', {})

    def _get_val(key):
        val = payload.get(key)
        return val if val is not None else last_data.get(key)

    # 确定设备状态
    # 优先使用本次上报的 relay_status
    relay = payload.get('relay_status')
    
    # 获取进行中的充电记录，用于辅助判断状态
    record = ChargingRecord.query.filter_by(device_id=device.id, status='ongoing').first()
    
    # 获取最后活跃时间，用于判断设备是否真的在线
    import time as _time
    last_seen_raw = redis_client.get(f'last_seen:{device_id_str}')
    last_seen_ts = int(float(last_seen_raw)) if last_seen_raw else None
    now_ts = int(_time.time())
    device_stale = last_seen_ts and (now_ts - last_seen_ts) > 60  # 超过 60 秒无数据视为不稳定
    
    # 故障判定：只有当 relay_status 为 False 时才判 fault
    # relay_status=True 无论 risk_level 多高，都表示设备在充电（继电器导通）
    # risk_level 单独通过告警标签展示，不影响 status
    if relay is False:
        status = 'online'
    elif relay is True:
        # relay=True 时，无论 risk_level 多高，设备都在充电
        status = 'charging'
    elif payload.get('risk_level', 0) >= 3:
        # relay 未上报时，risk_level >= 3 才判 fault
        status = 'fault'
    elif record:
        # 本次未上报 relay_status，但有进行中的记录
        # 关键修复：如果设备已长时间失联（超过 5 分钟），不能仅凭 ongoing 记录就判为 charging
        if device_stale and last_seen_ts and (now_ts - last_seen_ts) > 300:
            # 设备失联超过 5 分钟，强制结束充电记录并判为离线
            print(f"[charging] 设备 {device_id_str} 有 ongoing 记录但已失联 {now_ts - last_seen_ts} 秒，强制结束充电")
            record.status = 'completed'
            record.end_time = _now()
            record.duration = int((record.end_time.replace(tzinfo=None) - record.start_time.replace(tzinfo=None)).total_seconds())
            status = 'offline'
        else:
            status = 'charging'
    else:
        # 默认保持当前状态或 online
        status = payload.get('status', device.status or 'online')

    device.status      = status if status in ('online', 'offline', 'charging', 'fault') else 'online'
    device.last_online = _now()
    db.session.commit()

    voltage_val = _get_val('voltage')
    current_val = _get_val('current')
    power_val = _get_val('power')
    if power_val is None and voltage_val is not None and current_val is not None:
        try:
            power_val = float(voltage_val) * float(current_val)
        except Exception:
            power_val = None

    dynamic_resistance_val = _normalize_resistance_to_mohm(_get_val('dynamic_resistance'))

    realtime_frame = {
        'type':      'realtime_data',
        'device_id': device_id_str,
        'timestamp': timestamp,
        'data': {
            # charging_circuit
            'voltage':     voltage_val,
            'current':     current_val,
            'avg_current': _get_val('avg_current'),
            'power':       power_val,
            # battery
            'battery_voltage':      _get_val('battery_voltage'),
            'battery_temp_ear':     _get_val('battery_temp_ear'),
            'battery_temp_surface': _get_val('battery_temp_surface'),
            'temperature':          _get_val('battery_temp_ear'), # 映射主温度供前端显示
            # risk features
            'dynamic_resistance': dynamic_resistance_val,
            'temp_rise_rate':     _get_val('temp_rise_rate'),
            'ripple_ratio':       _get_val('ripple_ratio'),
            # status
            'risk_level':   _get_val('risk_level'),
            'relay_status': relay if relay is not None else (True if record else False),
            'wifi_status':  _get_val('wifi_status'),
            'sle_status':   _get_val('sle_status'),
            'bs21_online':  _get_val('bs21_online'),
            'status':       status,
            # 设备端自动切断原因（新增字段）
            'cutoff_reason':        payload.get('cutoff_reason', 'normal') or 'normal',
            'cutoff_trigger_value': payload.get('cutoff_trigger_value', 0.0),
        }
    }

    # 存入 MySQL 数据库持久化
    record = _save_charging_data(device, realtime_frame, record)

    # 如果有进行中的记录，更新实时帧中的累计数据
    if record and realtime_frame['data'].get('status') == 'charging' and getattr(record, 'status', None) == 'ongoing':
        duration = int((_now() - record.start_time.replace(tzinfo=None)).total_seconds())
        # 防御性处理：duration 异常大时（超过30天），视为数据错误，重置为0
        if duration > 2592000:
            print(f'[charging] 警告: duration 异常大 ({duration}s ≈ {duration/86400:.1f}天)，重置为 0。record.start_time={record.start_time}')
            duration = 0
        # 计算当前平均功率
        data_points = ChargingData.query.filter_by(record_id=record.id).all()
        avg_p = 0
        if data_points:
            powers = []
            for dp in data_points:
                if dp.power is not None:
                    powers.append(dp.power)
                elif dp.voltage is not None and dp.current is not None:
                    try:
                        powers.append(float(dp.voltage) * float(dp.current))
                    except Exception:
                        pass
            avg_p = sum(powers) / len(powers) if powers else 0
        
        # 简单估算电量：平均功率(W) * 时长(h) / 1000
        energy = round(avg_p * (duration / 3600) / 1000, 3)
        realtime_frame['data']['duration'] = duration
        realtime_frame['data']['charged_kwh'] = energy
        print(f'[charging] 实时统计: duration={duration}s, energy={energy}kWh')

    # 存入 Redis 供快速读取
    redis_client.set_json(f'realtime:{device_id_str}', realtime_frame, ttl=600)

    # 通过 WebSocket 推送给前端（两个房间都要推）
    from app.websocket.realtime import push_realtime_data, push_status_change
    push_realtime_data(device_id_str, realtime_frame)

    # 状态变更时也推全局房间，让设备列表页自动刷新
    push_status_change(device_id_str, status)

    # 通过 AMQP 属性上报（快速通道）确认命令执行结果
    # relay_status 在 realtime_frame['data'] 中已确定
    if relay is not None:
        from app.services.control_service import handle_property_confirm_command
        handle_property_confirm_command(device_id_str, relay, current_val)

    # 触发告警引擎检查
    from app.services.algorithm.alert_engine import check_alerts
    check_alerts(device_id_str, realtime_frame['data'])

    # 解析设备端自动切断原因（设备自主保护 → 生成告警记录）
    # cutoff_reason 非 normal/manual/空 时表示是设备保护性切断
    cutoff_reason = payload.get('cutoff_reason', 'normal') or 'normal'
    cutoff_trigger_value = payload.get('cutoff_trigger_value', 0.0) or 0.0
    if cutoff_reason not in ('normal', 'manual', ''):
        from app.services.algorithm.alert_engine import record_device_cutoff
        record_device_cutoff(device_id_str, cutoff_reason, cutoff_trigger_value)


def _save_charging_data(device, frame, record=None):
    data = frame['data']
    if record is None:
        record = ChargingRecord.query.filter_by(device_id=device.id, status='ongoing').first()

    print(f'[_save_charging_data] status={data["status"]}, existing_record={record is not None}')

    # 预先确定实际用户 ID，供后面使用
    actual_user_id = device.owner_id
    if not actual_user_id:
        try:
            from app.models.user import User
            test_user = User.query.first()
            if test_user:
                actual_user_id = test_user.id
        except Exception as e:
            print(f"[Warning] 获取测试用户失败: {e}")

    # 如果当前设备状态是 charging（充电中）
    if data['status'] == 'charging':
        # 1. 如果没有进行中的充电订单，自动创建一条
        if not record:
            if not actual_user_id:
                print("\n" + "🚨"*15)
                print("🚨 [拦截报错] 数据库的 users 表为空，无法创建记录！")
                print("🚨"*15 + "\n")
                return None

            record = ChargingRecord(
                device_id  = device.id,
                user_id    = actual_user_id,
                start_time = _now(),
                status     = 'ongoing'
            )
            db.session.add(record)
            db.session.flush()

        # 1.5 自动创建电池档案（如果不存在）
        battery = Battery.query.filter_by(device_id=device.id).first()
        if not battery:
            if actual_user_id:
                battery = Battery(
                    device_id=device.id,
                    user_id=actual_user_id,
                    battery_name=f"电池-{device.device_id[-4:]}",
                    brand="通用型"
                )
                db.session.add(battery)

        # 2. 存入这条实时的详细数据点
        dp = ChargingData(
            device_id            = device.device_id,
            record_id            = record.id,
            timestamp            = frame['timestamp'],
            voltage              = data.get('voltage'),
            current              = data.get('current'),
            avg_current          = data.get('avg_current'),
            power                = data.get('power'),
            battery_voltage      = data.get('battery_voltage'),
            battery_temp_ear     = data.get('battery_temp_ear'),
            battery_temp_surface = data.get('battery_temp_surface'),
            dynamic_resistance   = _normalize_resistance_to_mohm(data.get('dynamic_resistance')),
            temp_rise_rate       = data.get('temp_rise_rate'),
            ripple_ratio         = data.get('ripple_ratio'),
            risk_level           = data.get('risk_level'),
            relay_status         = data.get('relay_status'),
            wifi_status          = data.get('wifi_status'),
            sle_status           = data.get('sle_status'),
            bs21_online          = data.get('bs21_online'),
            status               = data['status'],
        )
        db.session.add(dp)

        # 3. 实时更新充电记录统计信息（时长、平均功率、电量、最高温）
        raw_duration = int((_now() - record.start_time.replace(tzinfo=None)).total_seconds())
        # 防御：duration 超过 30 天时视为异常数据，重置为 0
        record.duration = raw_duration if raw_duration < 2592000 else 0
        data_points = ChargingData.query.filter_by(record_id=record.id).all()
        if data_points:
            powers = []
            for p in data_points:
                if p.power is not None:
                    powers.append(p.power)
                elif p.voltage is not None and p.current is not None:
                    try:
                        powers.append(float(p.voltage) * float(p.current))
                    except Exception:
                        pass
            temps  = [p.battery_temp_ear for p in data_points if p.battery_temp_ear is not None]
            if powers:
                record.avg_power = round(sum(powers) / len(powers), 2)
                record.energy_kwh = round(record.avg_power * (record.duration / 3600) / 1000, 3)
            if temps:
                record.max_temperature = max(temps)
            
            # 实时统计预警次数
            from app.models.alert import Alert
            record.alert_count = Alert.query.filter(
                Alert.device_id == device.id,
                Alert.created_at >= record.start_time
            ).count()

        _refresh_battery_avg_resistance_realtime(device.id)

    # 如果收到停止或故障指令，结算当前的充电订单
    elif record and data['status'] in ('stopped', 'fault', 'online'):
        record.end_time = _now()
        record.status   = 'completed'
        record.duration = int((record.end_time.replace(tzinfo=None) - record.start_time.replace(tzinfo=None)).total_seconds())

        # 汇总充电统计信息（最后一次精准校验）
        data_points = ChargingData.query.filter_by(record_id=record.id).all()
        if data_points:
            powers = [dp.power for dp in data_points if dp.power]
            temps  = [dp.battery_temp_ear for dp in data_points if dp.battery_temp_ear]
            resists = [dp.dynamic_resistance for dp in data_points if dp.dynamic_resistance]
            
            record.avg_power       = round(sum(powers) / len(powers), 2) if powers else 0
            record.max_temperature = max(temps) if temps else 0
            # 计算总电量
            record.energy_kwh = round((record.avg_power or 0) * (record.duration / 3600) / 1000, 3)
            
            # 统计预警次数
            from app.models.alert import Alert
            record.alert_count = Alert.query.filter(
                Alert.device_id == device.id,
                Alert.created_at >= record.start_time
            ).count()
        
        # 结算后更新电池统计信息
        _update_battery_stats_on_completion(device.id)

    db.session.commit()
    print(f'[_save_charging_data] 数据库最终提交完成, record_id={record.id if record else "None"}')
    return record

def _update_battery_stats_on_completion(device_db_id):
    """刷新电池统计和健康度（按充电记录汇总）"""
    try:
        battery = Battery.query.filter_by(device_id=device_db_id).first()
        if not battery:
            return

        # 统计充电次数、总时长和平均内阻
        from sqlalchemy import func
        stats = db.session.query(
            func.count(ChargingRecord.id),
            func.sum(ChargingRecord.duration)
        ).filter(
            ChargingRecord.device_id == device_db_id,
            ChargingRecord.status.in_(('completed', 'interrupted'))
        ).first()

        # 计算历史平均内阻
        avg_res = db.session.query(func.avg(ChargingData.dynamic_resistance)).join(
            ChargingRecord, ChargingData.record_id == ChargingRecord.id
        ).filter(
            ChargingRecord.device_id == device_db_id,
            ChargingRecord.status.in_(('completed', 'interrupted')),
            ChargingData.dynamic_resistance > 0
        ).scalar()

        battery.charge_count = stats[0] or 0
        battery.total_duration = stats[1] or 0
        battery.avg_resistance = round(float(avg_res or 0), 3)

        # 统计预警次数
        from app.models.alert import Alert
        battery.alert_count = Alert.query.filter_by(device_id=device_db_id).count()

        # 重新计算健康度
        from app.services.algorithm.health_score import calculate_health
        calculate_health(battery)
        
        db.session.commit()
        print(f'[Battery] 已更新设备 {device_db_id} 的电池统计数据')
    except Exception as e:
        db.session.rollback()
        print(f'[Battery] 更新统计数据失败: {e}')
