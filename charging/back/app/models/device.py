"""
设备模型
"""
from app.extensions import db
from .base import BaseModel


class Device(BaseModel):
    __tablename__ = 'devices'

    id          = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id   = db.Column(db.String(50), unique=True, nullable=False, index=True)
    device_type = db.Column(db.Enum('WS63', 'WS63E', 'WS63Pro', 'WS63Mini', 'WS63Plus'), nullable=False, default='WS63')
    device_name = db.Column(db.String(100))
    community_id = db.Column(db.Integer)
    location    = db.Column(db.String(255))
    status      = db.Column(
        db.Enum('online', 'offline', 'charging', 'fault'),
        default='offline', nullable=False, index=True
    )
    owner_id    = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), index=True)
    bind_time   = db.Column(db.DateTime)
    last_online = db.Column(db.DateTime)

    def to_dict(self):
        return super().to_dict()

    # 关联
    charging_records = db.relationship('ChargingRecord', backref='device', lazy='dynamic')
    alerts           = db.relationship('Alert', backref='device', lazy='dynamic')
    commands         = db.relationship('Command', backref='device', lazy='dynamic')
