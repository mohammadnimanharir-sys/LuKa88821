"""
预警模型
"""
from sqlalchemy.orm import joinedload
from app.extensions import db
from .base import BaseModel


# 风险等级：0=健康(healthy), 1=观察(observe), 2=防护(protect), 3=紧急(emergency)
RISK_LEVEL_MAP = {
    0: 'healthy',
    1: 'observe',
    2: 'protect',
    3: 'emergency',
}


class Alert(BaseModel):
    __tablename__ = 'alerts'

    id            = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id     = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False, index=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    type          = db.Column(db.String(30), nullable=False, index=True)
    level         = db.Column(db.Enum('high', 'medium', 'low'), nullable=False)
    trigger_value = db.Column(db.Float)
    threshold     = db.Column(db.Float)
    unit          = db.Column(db.String(10))
    action        = db.Column(db.String(100))
    description   = db.Column(db.Text)
    is_read       = db.Column(db.Boolean, default=False, index=True)
    device_str_id = db.Column(db.String(50))  # 冗余存储设备字符串 ID，方便展示
    risk_level    = db.Column(db.Integer, default=0)  # 0=健康, 1=观察, 2=防护, 3=紧急

    # device 关联由 SQLAlchemy 根据 ForeignKey 自动生成，可直接用 Alert.device 做 joinedload

    def to_dict(self, device=None):
        """覆盖基类方法，添加前端需要的字段"""
        d = super().to_dict()
        # 添加前端需要的等级字段（emergency/protect/observe/healthy）
        d['type'] = RISK_LEVEL_MAP.get(self.risk_level, 'healthy')
        # 添加 message 字段（前端显示用）
        d['message'] = self._build_message()
        # 添加 device_name 字段（前端显示用）
        # device 由 API 层通过 joinedload 预加载传入
        if device:
            d['device_name'] = device.device_name or device.device_id
        else:
            d['device_name'] = self.device_str_id or ''
        # 确保 device_id 是字符串（前端跳转用）
        d['device_id'] = self.device_str_id or ''
        # created_at 已由基类 to_dict() 转为 ISO 字符串，无需额外处理
        return d

    def _build_message(self):
        """构建告警消息"""
        type_names = {
            'overvoltage': '电压过高',
            'undervoltage': '电压过低',
            'overcurrent': '电流过高',
            'temperature': '温度过高',
            'temp_rise': '温升速率异常',
            'ripple': '纹波系数异常',
        }
        type_name = type_names.get(self.type, self.type)
        trigger = self.trigger_value
        threshold = self.threshold
        unit = self.unit or ''

        if trigger is not None and threshold is not None:
            return f'{type_name}：当前值 {trigger}{unit}，阈值 {threshold}{unit}，{self.action or ""}'
        if trigger is not None:
            return f'{type_name}：当前值 {trigger}{unit}，{self.action or ""}'
        return f'{type_name}：{self.action or ""}'
