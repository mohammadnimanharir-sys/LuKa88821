"""
充电记录模型
"""
from app.extensions import db
from .base import BaseModel


class ChargingRecord(BaseModel):
    __tablename__ = 'charging_records'

    id           = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id    = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False, index=True)
    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    start_time   = db.Column(db.DateTime, nullable=False)
    end_time     = db.Column(db.DateTime)
    duration     = db.Column(db.Integer)          # 秒
    energy_kwh   = db.Column(db.Float)            # kWh
    avg_power    = db.Column(db.Float)            # W
    max_temperature = db.Column(db.Float)        # ℃
    alert_count  = db.Column(db.Integer, default=0)
    status       = db.Column(db.Enum('ongoing', 'completed', 'interrupted'), default='ongoing')

    def to_dict(self):
        """覆盖基类方法，添加前端需要的字段"""
        d = super().to_dict()
        # 添加 device_name 和 device_id（字符串）字段
        from app.models.device import Device
        dev = Device.query.get(self.device_id)
        if dev:
            d['device_name'] = dev.device_name or dev.device_id
            d['device_id'] = dev.device_id  # 字符串ID
        else:
            d['device_name'] = ''
            d['device_id'] = ''
        # 返回时间戳而非 ISO 字符串，避免前端时区解析不一致
        if self.start_time:
            d['start_time'] = int(self.start_time.timestamp())
        else:
            d['start_time'] = None
        if self.end_time:
            d['end_time'] = int(self.end_time.timestamp())
        else:
            d['end_time'] = None
        return d


class ChargingData(BaseModel):
    """原始充电数据点（按天分表逻辑在应用层处理）"""
    __tablename__ = 'charging_data'

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id  = db.Column(db.String(50), nullable=False, index=True)
    record_id  = db.Column(db.Integer, db.ForeignKey('charging_records.id'), index=True)
    timestamp  = db.Column(db.Integer, nullable=False, index=True)

    # charging_circuit
    voltage         = db.Column(db.Float)
    current         = db.Column(db.Float)
    avg_current     = db.Column(db.Float)
    power           = db.Column(db.Float)

    # battery
    battery_voltage      = db.Column(db.Float)
    battery_temp_ear     = db.Column(db.Float)
    battery_temp_surface = db.Column(db.Float)

    # risk_assessment_feature_value
    dynamic_resistance = db.Column(db.Float)
    temp_rise_rate     = db.Column(db.Float)
    ripple_ratio       = db.Column(db.Float)

    # device_status_and_warning
    risk_level    = db.Column(db.Integer)
    relay_status  = db.Column(db.Boolean)
    wifi_status   = db.Column(db.Boolean)
    sle_status    = db.Column(db.Boolean)
    bs21_online   = db.Column(db.Boolean)

    status = db.Column(db.String(20))
