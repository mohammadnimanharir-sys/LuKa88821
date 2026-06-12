"""
电池健康度评分算法
权重：内阻 40%、温升 30%、充电次数 20%、预警次数 10%
"""
from datetime import datetime


def calculate_health(battery):
    """
    计算电池健康度
    :param battery: Battery 模型实例
    :return: dict 包含各维度评分和综合评分
    """
    resistance_score = _score_resistance(battery.avg_resistance)
    temp_score       = _score_temp(battery)
    cycle_score      = _score_cycle(battery.charge_count)
    alert_score      = _score_alert(battery.alert_count)

    health_score = (
        resistance_score * 0.4 +
        temp_score       * 0.3 +
        cycle_score      * 0.2 +
        alert_score      * 0.1
    )

    need_replace = health_score < 40

    # 更新数据库
    battery.resistance_score = round(resistance_score, 1)
    battery.temp_score       = round(temp_score, 1)
    battery.cycle_score      = round(cycle_score, 1)
    battery.alert_score      = round(alert_score, 1)
    battery.health_score     = round(health_score, 1)
    battery.need_replace     = need_replace
    battery.last_scored_at   = datetime.utcnow()

    from app.extensions import db
    db.session.commit()

    return {
        'health_score':     round(health_score, 1),
        'resistance_score': round(resistance_score, 1),
        'temp_score':       round(temp_score, 1),
        'cycle_score':      round(cycle_score, 1),
        'alert_score':      round(alert_score, 1),
        'need_replace':     need_replace
    }


def _score_resistance(avg_resistance):
    """内阻评分：内阻越低越好，基准 50mΩ"""
    if not avg_resistance or avg_resistance <= 0:
        return 100
    if avg_resistance <= 50:
        return 100
    if avg_resistance <= 100:
        return 100 - (avg_resistance - 50) * 1.0
    if avg_resistance <= 200:
        return 50 - (avg_resistance - 100) * 0.3
    return max(0, 20 - (avg_resistance - 200) * 0.1)


def _score_temp(battery):
    """温升评分：基于历史预警中温度异常次数"""
    from app.models.alert import Alert
    temp_alerts = Alert.query.filter_by(
        device_id=battery.device_id,
        type='temperature'
    ).count()

    if temp_alerts == 0:
        return 100
    if temp_alerts <= 3:
        return 80
    if temp_alerts <= 10:
        return 60
    return max(0, 60 - (temp_alerts - 10) * 2)


def _score_cycle(charge_count):
    """充电次数评分：假设设计寿命 500 次"""
    if not charge_count:
        return 100
    ratio = charge_count / 500
    if ratio <= 0.5:
        return 100
    if ratio <= 0.8:
        return 100 - (ratio - 0.5) / 0.3 * 30
    if ratio <= 1.0:
        return 70 - (ratio - 0.8) / 0.2 * 40
    return max(0, 30 - (ratio - 1.0) * 20)


def _score_alert(alert_count):
    """预警次数评分"""
    if not alert_count:
        return 100
    if alert_count <= 5:
        return 100 - alert_count * 4
    if alert_count <= 20:
        return 80 - (alert_count - 5) * 2
    return max(0, 50 - (alert_count - 20) * 1)
