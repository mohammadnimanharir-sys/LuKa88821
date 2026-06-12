"""
预警引擎
实时检测各类异常并生成预警记录
依据 T/UNP 727-2025 国家标准，实现四级分级防护：
0=健康(healthy), 1=观察(observe), 2=防护(protect), 3=紧急(emergency)

【架构说明】
自动切断充电的逻辑已移至设备端（边缘计算），本模块只负责：
  1. 检测阈值/速率/纹波异常 → 生成告警记录 → 推送通知
  2. 解析设备上报的 cutoff_reason → 生成对应告警记录（由 record_device_cutoff 调用）
不再主动下发 cutoff 命令，彻底避免重复切断。
"""
from datetime import datetime
from app.extensions import db
from app.models.alert import Alert, RISK_LEVEL_MAP
from app.models.device import Device
from app.utils.redis_client import redis_client


# 预警阈值配置（依据 T/UNP 727-2025 国家标准）
# action 字段改为"设备自动切断"，表示由设备端执行保护动作
THRESHOLDS = {
    'overvoltage':  {'field': 'voltage',      'op': '>',  'value': 60,   'unit': 'V',  'action': '设备自动切断充电'},
    'undervoltage': {'field': 'voltage',      'op': '<',  'value': 40,   'unit': 'V',  'action': '推送通知'},
    'overcurrent':  {'field': 'current',      'op': '>',  'value': 10,   'unit': 'A',  'action': '设备自动切断充电'},
    'temperature':  {'field': 'temperature',  'op': '>',  'value': 60,   'unit': '℃', 'action': '设备自动切断充电'},
}

# 持续时间要求（秒）
DURATION_REQUIRED = {
    'overvoltage':  5,
    'undervoltage': 10,
    'overcurrent':  5,
    'temperature':  10,
}

# 四级风险等级判断阈值（依据项目描述）
# 观察级(1)：1项前兆参数轻微异常
# 防护级(2)：2项及以上前兆参数异常
# 紧急级(3)：核心前兆参数触发国标临界值
RISK_THRESHOLDS = {
    'temp_rise_rate':  5.0,   # 温升速率 ≥5℃/分钟 -> 观察级
    'temp_rise_rate_high': 10.0, # 温升速率 ≥10℃/分钟 -> 紧急级
    'ripple_ratio':   5.0,   # 纹波系数 >5% -> 观察级
    'ripple_ratio_high': 15.0, # 纹波系数 >15% -> 防护级（国标）
    'dynamic_resistance_change': 0.1, # 直流内阻突变 ≥10% -> 观察级
}


def check_alerts(device_id_str, data):
    """
    检查实时数据是否触发预警
    :param device_id_str: 设备字符串 ID
    :param data: 实时数据字典 {voltage, current, power, temperature, ...}
    """
    device = Device.query.filter_by(device_id=device_id_str).first()
    if not device:
        print(f'[Alert] 未找到设备: {device_id_str}')
        return

    if not device.owner_id:
        print(f'[Alert] 设备 {device_id_str} 尚未绑定用户，跳过告警检查')
        return

    triggered = []
    # 打印调试信息，方便排查
    # print(f'[Alert] 正在检查设备 {device_id_str} 的数据: {data}')

    # 1. 检查绝对阈值（电压、电流、温度）
    for alert_type, cfg in THRESHOLDS.items():
        field = cfg['field']
        val   = data.get(field)
        if val is None:
            continue

        triggered_now = (cfg['op'] == '>' and val > cfg['value']) or \
                        (cfg['op'] == '<' and val < cfg['value'])

        duration_key = f'alert_duration:{device_id_str}:{alert_type}'
        active_key = f'alert_active:{device_id_str}:{alert_type}'

        if triggered_now:
            # 累计持续时间
            current_duration = int(redis_client.get(duration_key) or 0) + 3
            redis_client.set(duration_key, current_duration, ttl=60)

            required = DURATION_REQUIRED.get(alert_type, 5)
            if current_duration >= required:
                if not redis_client.exists(active_key):
                    redis_client.set(active_key, '1', ttl=3600)
                    triggered.append((alert_type, cfg, val, 3))  # 绝对阈值触发 -> 紧急级(3)
        else:
            # 条件解除，重置计时
            redis_client.delete(duration_key)
            redis_client.delete(active_key)

    # 2. 检查温升速率（> 5℃/分钟 -> 观察级，> 10℃/分钟 -> 紧急级）
    risk_level_temp = _check_temp_rise(device_id_str, data.get('temperature'))
    if risk_level_temp >= 1:
        active_key = f'alert_active:{device_id_str}:temp_rise'
        if not redis_client.exists(active_key):
            redis_client.set(active_key, '1', ttl=3600)
            cfg = {'unit': '℃/min', 'action': '推送通知' if risk_level_temp == 1 else '设备自动切断充电'}
            triggered.append(('temp_rise', cfg, risk_level_temp, risk_level_temp))

    # 3. 检查纹波系数（> 5% -> 观察级，> 15% -> 防护级）
    risk_level_ripple = _check_ripple(device_id_str, data)
    if risk_level_ripple >= 1:
        active_key = f'alert_active:{device_id_str}:ripple'
        if not redis_client.exists(active_key):
            redis_client.set(active_key, '1', ttl=3600)
            cfg = {'unit': '%', 'action': '推送通知' if risk_level_ripple == 1 else '限流干预'}
            triggered.append(('ripple', cfg, risk_level_ripple, risk_level_ripple))

    if triggered:
        print(f'[Alert] 设备 {device_id_str} 触发告警: {[t[0] for t in triggered]}')

    # 生成预警记录（取最高风险等级）
    # 注意：不再下发 cutoff 命令，设备端已自主执行切断，此处只记录告警
    for alert_type, cfg, trigger_val, risk_level in triggered:
        _create_alert(device, alert_type, cfg, trigger_val, risk_level)


def _check_temp_rise(device_id_str, temperature):
    """检查温升速率，返回风险等级（0=健康, 1=观察, 3=紧急）"""
    if temperature is None:
        return 0

    key = f'temp_history:{device_id_str}'
    redis_client.lpush(key, f'{datetime.utcnow().timestamp()}:{temperature}')
    redis_client.ltrim(key, 0, 19)  # 保留最近 20 个点
    redis_client.expire(key, 120)

    history = redis_client.lrange(key, 0, -1)
    if len(history) < 10:
        return 0

    try:
        oldest = history[-1].split(':')
        newest = history[0].split(':')
        dt = float(newest[0]) - float(oldest[0])
        dT = float(newest[1]) - float(oldest[1])
        if dt > 0:
            rate = dT / dt * 60  # ℃/分钟
            if rate > 10:
                return 3  # 紧急级
            elif rate > 5:
                return 1  # 观察级
    except (ValueError, IndexError):
        pass

    return 0


def _check_ripple(device_id_str, data):
    """检查纹波系数，返回风险等级（0=健康, 1=观察, 2=防护）"""
    voltage = data.get('voltage')
    if voltage is None or voltage == 0:
        return 0

    key = f'voltage_window:{device_id_str}'
    redis_client.lpush(key, str(voltage))
    redis_client.ltrim(key, 0, 9)
    redis_client.expire(key, 60)

    window = [float(v) for v in redis_client.lrange(key, 0, -1)]
    if len(window) < 5:
        return 0

    vmax = max(window)
    vmin = min(window)
    vavg = sum(window) / len(window)
    ripple = (vmax - vmin) / vavg * 100

    if ripple > 15:
        return 2  # 防护级
    elif ripple > 5:
        return 1  # 观察级

    return 0


def _create_alert(device, alert_type, cfg, trigger_val, risk_level):
    """写入预警记录并推送通知"""
    from app.services.notification.wechat_push import push_alert_notification

    alert = Alert(
        device_id     = device.id,
        user_id       = device.owner_id,
        type          = alert_type,
        level         = 'high' if risk_level >= 3 else ('medium' if risk_level >= 2 else 'low'),
        trigger_value = trigger_val,
        threshold     = cfg.get('value'),
        unit          = cfg.get('unit', ''),
        action        = cfg.get('action', ''),
        device_str_id = device.device_id,
        risk_level    = risk_level,
    )
    db.session.add(alert)
    db.session.commit()

    # 异步推送通知
    try:
        push_alert_notification(device.owner_id, alert)
    except Exception as e:
        print(f'[Alert] 推送通知失败: {e}')


# cutoff_reason -> 告警配置映射
_CUTOFF_REASON_CFG = {
    'overvoltage': {'value': 60,  'unit': 'V',      'action': '设备自动切断充电'},
    'overcurrent': {'value': 10,  'unit': 'A',      'action': '设备自动切断充电'},
    'temperature': {'value': 60,  'unit': '℃',     'action': '设备自动切断充电'},
    'temp_rise':   {'value': 10,  'unit': '℃/min', 'action': '设备自动切断充电'},
}


def record_device_cutoff(device_id_str, cutoff_reason, cutoff_trigger_value):
    """
    接收设备端上报的自动切断事件，生成告警记录。
    由 charging_service.process_device_data 在解析到
    cutoff_reason（非 normal/manual/空）时调用。
    """
    if not cutoff_reason or cutoff_reason in ('normal', 'manual', ''):
        return

    device = Device.query.filter_by(device_id=device_id_str).first()
    if not device or not device.owner_id:
        return

    cfg = _CUTOFF_REASON_CFG.get(cutoff_reason)
    if not cfg:
        # 未知原因，使用通用配置
        cfg = {'value': None, 'unit': '', 'action': '设备自动切断充电'}

    # 防重复：同一设备同一原因 1 小时内只记录一次
    dedup_key = f'cutoff_alert:{device_id_str}:{cutoff_reason}'
    if redis_client.exists(dedup_key):
        return
    redis_client.set(dedup_key, '1', ttl=3600)

    print(f'[Alert] 设备 {device_id_str} 上报自动切断: reason={cutoff_reason}, value={cutoff_trigger_value}')
    _create_alert(device, cutoff_reason, cfg, cutoff_trigger_value, risk_level=3)
