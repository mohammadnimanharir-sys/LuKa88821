"""JWT 身份：载荷中 sub 为字符串，业务层统一转为 int。"""
from flask_jwt_extended import get_jwt_identity
from app.models.user import User


def current_user_id() -> int:
    return int(get_jwt_identity())


def current_user_role() -> str:
    """获取当前用户的角色（owner / property）"""
    uid = current_user_id()
    user = User.query.get(uid)
    return user.role if user else 'owner'
