"""
电池档案模型
"""
from app.extensions import db
from .base import BaseModel


class Battery(BaseModel):
    __tablename__ = 'batteries'

    id           = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id    = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False, index=True)
    user_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    battery_name = db.Column(db.String(100))
    brand        = db.Column(db.String(50))
    capacity     = db.Column(db.Float)   # Ah

    # 统计数据
    charge_count    = db.Column(db.Integer, default=0)
    total_duration  = db.Column(db.Integer, default=0)   # 秒
    avg_resistance  = db.Column(db.Float, default=0)     # mΩ
    alert_count     = db.Column(db.Integer, default=0)

    # 健康度评分（0-100）
    health_score      = db.Column(db.Float, default=100)
    resistance_score  = db.Column(db.Float, default=100)
    temp_score        = db.Column(db.Float, default=100)
    cycle_score       = db.Column(db.Float, default=100)
    alert_score       = db.Column(db.Float, default=100)

    need_replace = db.Column(db.Boolean, default=False)
    last_scored_at = db.Column(db.DateTime)
