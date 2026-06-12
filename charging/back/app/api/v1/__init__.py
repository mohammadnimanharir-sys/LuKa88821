from flask import Blueprint
from .auth import auth_bp
from .device import device_bp
from .charging import charging_bp
from .alert import alert_bp
from .control import control_bp
from .battery import battery_bp

v1_bp = Blueprint('v1', __name__)

v1_bp.register_blueprint(auth_bp,     url_prefix='/auth')
v1_bp.register_blueprint(device_bp,   url_prefix='/devices')
v1_bp.register_blueprint(charging_bp, url_prefix='/charging')
v1_bp.register_blueprint(alert_bp,    url_prefix='/alerts')
v1_bp.register_blueprint(control_bp,  url_prefix='/control')
v1_bp.register_blueprint(battery_bp,  url_prefix='/batteries')
