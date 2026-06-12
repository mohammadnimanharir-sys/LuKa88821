"""
预警 API
"""
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.utils.jwt_identity import current_user_id, current_user_role
from app.extensions import db
from sqlalchemy.orm import joinedload
from app.models.alert import Alert
from app.models.device import Device
from app.utils.response import success, error, paginate

alert_bp = Blueprint('alert', __name__)

# 前端传入的等级 -> 后端 level 字段的映射
LEVEL_MAP = {
    'emergency': 'high',
    'protect':   'medium',
    'observe':   'low',
    'healthy':   None,   # 健康级无告警记录
}


@alert_bp.get('')
@jwt_required()
def list_alerts():
    user_id    = current_user_id()
    user_role  = current_user_role()
    page       = int(request.args.get('page', 1))
    page_size  = int(request.args.get('page_size', 20))
    alert_type = request.args.get('type')   # 前端传的是等级：emergency/protect/observe/healthy
    is_read    = request.args.get('is_read')

    # 物业用户看全部告警，普通用户只看自己的
    if user_role == 'property':
        q = Alert.query.options(joinedload(Alert.device))
    else:
        q = Alert.query.filter_by(user_id=user_id).options(joinedload(Alert.device))

    # 支持按等级筛选（前端传的是等级名称，需要映射到后端的 level 字段）
    if alert_type:
        if alert_type == 'healthy':
            # 健康级：不返回任何告警记录（构造一个查不到的条件）
            q = q.filter(Alert.id < 0)
        elif alert_type in LEVEL_MAP:
            q = q.filter_by(level=LEVEL_MAP[alert_type])
        else:
            # 兼容：如果传的是告警类型（overvoltage等），按 type 过滤
            q = q.filter_by(type=alert_type)

    if is_read is not None:
        q = q.filter_by(is_read=(is_read == 'true'))

    q = q.order_by(Alert.created_at.desc())
    total   = q.count()
    alerts  = q.offset((page - 1) * page_size).limit(page_size).all()

    return paginate([a.to_dict(device=a.device) for a in alerts], total, page, page_size)


@alert_bp.get('/unread-count')
@jwt_required()
def unread_count():
    user_role = current_user_role()
    if user_role == 'property':
        count = Alert.query.filter_by(is_read=False).count()
    else:
        user_id = current_user_id()
        count = Alert.query.filter_by(user_id=user_id, is_read=False).count()
    return success({'count': count})


@alert_bp.get('/<int:alert_id>')
@jwt_required()
def get_alert(alert_id):
    user_role = current_user_role()
    alert   = Alert.query.options(joinedload(Alert.device)).get_or_404(alert_id)

    # 普通用户只能看自己的告警，物业用户可以看所有告警
    if user_role != 'property' and alert.user_id != current_user_id():
        return error('无权访问', 403, 403)

    return success(alert.to_dict(device=alert.device))


@alert_bp.put('/<int:alert_id>/read')
@jwt_required()
def mark_read(alert_id):
    user_role = current_user_role()
    alert   = Alert.query.get_or_404(alert_id)

    # 普通用户只能操作自己的告警，物业用户可以操作所有告警
    if user_role != 'property' and alert.user_id != current_user_id():
        return error('无权操作', 403, 403)

    alert.is_read = True
    db.session.commit()

    return success(message='已标记为已读')


@alert_bp.put('/read-all')
@jwt_required()
def mark_all_read():
    """将当前用户可见的所有告警标记为已读"""
    user_role = current_user_role()
    if user_role == 'property':
        updated = Alert.query.filter_by(is_read=False).update({'is_read': True})
    else:
        user_id = current_user_id()
        updated = Alert.query.filter_by(user_id=user_id, is_read=False).update({'is_read': True})
    db.session.commit()
    return success(message=f'已将 {updated} 条告警标记为已读')
