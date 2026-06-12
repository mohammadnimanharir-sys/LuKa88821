"""
Flask 扩展实例（避免循环导入）
"""
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_socketio import SocketIO
from apscheduler.schedulers.background import BackgroundScheduler

db = SQLAlchemy()
jwt = JWTManager()


@jwt.user_identity_loader
def _jwt_user_identity(identity):
    """PyJWT 要求 JWT 中 sub 为字符串，避免受保护接口返回 422 Invalid token。"""
    if identity is None:
        return None
    return str(identity)
migrate = Migrate()
socketio = SocketIO()
scheduler = BackgroundScheduler(timezone='Asia/Shanghai')
