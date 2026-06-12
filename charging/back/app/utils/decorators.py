"""
常用装饰器
"""
from functools import wraps
from flask import request
from flask_jwt_extended import verify_jwt_in_request
from app.utils.jwt_identity import current_user_id
from .response import error


def owner_required(fn):
    """要求 owner 角色"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        from app.models.user import User
        user = User.query.get(current_user_id())
        if not user or user.role != 'owner':
            return error('需要车主权限', 403, 403)
        return fn(*args, **kwargs)
    return wrapper


def property_required(fn):
    """要求 property 角色"""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        from app.models.user import User
        user = User.query.get(current_user_id())
        if not user or user.role != 'property':
            return error('需要物业管理员权限', 403, 403)
        return fn(*args, **kwargs)
    return wrapper
