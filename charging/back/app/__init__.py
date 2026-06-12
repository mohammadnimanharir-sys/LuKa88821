"""
Flask 应用工厂
"""
from flask import Flask
from flask_cors import CORS
from .config import config_by_name
from .extensions import db, jwt, migrate, socketio, scheduler
from .jwt_decode_compat import apply as apply_jwt_decode_compat


def create_app(config_name='development'):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    # 须在首次校验 JWT 前执行，兼容旧 token 中整数 sub（否则 PyJWT 2 返回 422）
    apply_jwt_decode_compat()

    # 初始化扩展
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    socketio.init_app(app, cors_allowed_origins='*')
    CORS(app, resources={r'/api/*': {'origins': '*'}})

    # 注册蓝图
    from .api.v1 import v1_bp
    app.register_blueprint(v1_bp, url_prefix='/api/v1')

    # 启动定时任务
    if not scheduler.running:
        from .tasks import register_tasks
        register_tasks(scheduler, app)
        scheduler.start()

    # 启动 AMQP 长连接（接收设备数据）
    # 避免 Flask debug reloader 的子进程重复启动
    import os
    if os.environ.get('WERKZEUG_RUN_MAIN') != 'false':
        with app.app_context():
            from .services.iot.amqp_handler import start_amqp
            start_amqp(app)

    # 注册 Socket.IO 事件（须在首次 AMQP 消息前加载，否则 connect 未生效）
    from .websocket import realtime as _realtime_socketio  # noqa: F401

    return app
