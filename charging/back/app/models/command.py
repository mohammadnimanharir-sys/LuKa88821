"""
指令模型
"""
from app.extensions import db
from .base import BaseModel


class Command(BaseModel):
    __tablename__ = 'commands'

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id  = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False, index=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    command    = db.Column(db.String(30), nullable=False)   # cutoff / resume / reset
    request_id = db.Column(db.String(64), unique=True)
    status     = db.Column(
        db.Enum('pending', 'success', 'failed', 'timeout'),
        default='pending', nullable=False
    )
    response   = db.Column(db.Text)
    sent_at    = db.Column(db.DateTime)
    acked_at   = db.Column(db.DateTime)
