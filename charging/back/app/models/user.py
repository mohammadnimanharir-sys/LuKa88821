"""
用户模型
"""
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db
from .base import BaseModel


class User(BaseModel):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True, autoincrement=True)
    phone         = db.Column(db.String(11), unique=True, nullable=False, index=True)
    nickname      = db.Column(db.String(50))
    avatar        = db.Column(db.String(255))
    role          = db.Column(db.Enum('owner', 'property'), default='owner', nullable=False, index=True)
    status        = db.Column(db.SmallInteger, default=1, nullable=False)  # 1正常 0禁用
    password_hash = db.Column(db.String(255))

    # 微信 openid（用于模板消息推送）
    wechat_openid = db.Column(db.String(64))

    # 关联
    devices = db.relationship('Device', backref='owner', lazy='dynamic', foreign_keys='Device.owner_id')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return self.password_hash and check_password_hash(self.password_hash, password)

    def is_active(self):
        return self.status == 1

    def to_dict(self):
        d = super().to_dict()
        d.pop('wechat_openid', None)  # 不对外暴露
        return d
