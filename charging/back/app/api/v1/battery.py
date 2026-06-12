"""
电池档案 API
"""
from flask import Blueprint
from flask_jwt_extended import jwt_required
from app.utils.jwt_identity import current_user_id
from app.models.battery import Battery
from app.utils.response import success, error

battery_bp = Blueprint('battery', __name__)


@battery_bp.get('')
@jwt_required()
def list_batteries():
    user_id   = current_user_id()
    batteries = Battery.query.filter_by(user_id=user_id).all()
    return success([b.to_dict() for b in batteries])


@battery_bp.get('/<int:battery_id>')
@jwt_required()
def get_battery(battery_id):
    user_id = current_user_id()
    battery = Battery.query.get_or_404(battery_id)

    if battery.user_id != user_id:
        return error('无权访问', 403, 403)

    return success(battery.to_dict())


@battery_bp.get('/<int:battery_id>/health')
@jwt_required()
def get_health(battery_id):
    user_id = current_user_id()
    battery = Battery.query.get_or_404(battery_id)

    if battery.user_id != user_id:
        return error('无权访问', 403, 403)

    from app.services.algorithm.health_score import calculate_health
    health = calculate_health(battery)

    return success(health)
