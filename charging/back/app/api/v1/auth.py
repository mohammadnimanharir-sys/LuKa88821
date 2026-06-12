"""
认证 API
"""
import requests as http_requests
from flask import Blueprint, request, current_app
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required
)
from app.utils.jwt_identity import current_user_id
from app.extensions import db
from app.models.user import User
from app.utils.response import success, error

auth_bp = Blueprint('auth', __name__)


@auth_bp.post('/login')
def login():
    data     = request.json or {}
    phone    = data.get('phone', '').strip()
    password = data.get('password', '').strip()

    if not phone:
        return error('手机号不能为空')
    if not password:
        return error('请输入密码')

    user = User.query.filter_by(phone=phone).first()
    if not user or not user.check_password(password):
        return error('手机号或密码错误')

    if not user.is_active():
        return error('账号已被禁用', 403, 403)

    access_token  = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)

    return success({
        'access_token':  access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    })


@auth_bp.post('/wechat-login')
def wechat_login():
    """微信小程序登录：用 code 换取 openid，自动注册/登录"""
    data = request.json or {}
    code = data.get('code', '').strip()
    if not code:
        return error('缺少微信 code')

    appid = (current_app.config.get('WECHAT_APP_ID') or '').strip()
    secret = (current_app.config.get('WECHAT_APP_SECRET') or '').strip()
    if not appid or not secret or appid.startswith('your-') or secret.startswith('your-'):
        return error('微信登录未配置：请在 back/.env 设置 WECHAT_APP_ID / WECHAT_APP_SECRET（小程序）', 500, 500)

    try:
        resp = http_requests.get(
            'https://api.weixin.qq.com/sns/jscode2session',
            params={'appid': appid, 'secret': secret, 'js_code': code, 'grant_type': 'authorization_code'},
            timeout=10
        )
        wx = resp.json() if resp is not None else {}
    except Exception as e:
        return error(f'微信接口请求失败: {e}', 502, 502)

    errcode = wx.get('errcode')
    if errcode is not None and int(errcode) != 0:
        errmsg = wx.get('errmsg', '') or 'unknown'
        return error(f'微信授权失败({errcode}): {errmsg}')

    openid   = wx.get('openid', '')
    nickname = data.get('nickname', '').strip()
    avatar   = data.get('avatar', '').strip()
    if not openid:
        return error('微信授权失败：未获取到 openid')

    user = User.query.filter_by(wechat_openid=openid).first()
    if not user:
        # 首次微信登录自动注册，phone 暂时用 openid 后缀占位（可后续绑定）
        user = User(
            phone=f'wx_{openid[-8:]}',
            nickname=nickname or f'微信用户{openid[-4:]}',
            avatar=avatar or '',
            wechat_openid=openid
        )
        db.session.add(user)
        db.session.commit()
    else:
        # 更新昵称/头像（如微信授权带来）
        if nickname:
            user.nickname = nickname
        if avatar:
            user.avatar = avatar
        db.session.commit()

    if not user.is_active():
        return error('账号已被禁用', 403, 403)

    access_token  = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)

    return success({
        'access_token':  access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    })


@auth_bp.post('/set-password')
@jwt_required()
def set_password():
    data     = request.json or {}
    password = data.get('password', '').strip()
    if not password or len(password) < 6:
        return error('密码不能少于 6 位')

    user_id = current_user_id()
    user = User.query.get(user_id)
    if not user:
        return error('用户不存在', 404, 404)

    user.set_password(password)
    db.session.commit()
    return success(message='密码设置成功')


@auth_bp.post('/register')
def register():
    data     = request.json or {}
    phone    = data.get('phone', '').strip()
    nickname = data.get('nickname', '').strip()
    password = data.get('password', '').strip()

    if not phone:
        return error('手机号不能为空')
    if not password or len(password) < 6:
        return error('密码不能少于 6 位')

    if User.query.filter_by(phone=phone).first():
        return error('该手机号已注册，请直接登录')

    user = User(phone=phone, nickname=nickname or f'用户{phone[-4:]}')
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    access_token  = create_access_token(identity=user.id)
    refresh_token = create_refresh_token(identity=user.id)

    return success({
        'access_token':  access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    })


@auth_bp.post('/register-property')
def register_property():
    """
    注册物业管理员账号（需要超管密钥）
    请求体：{ phone, password, nickname?, admin_secret }
    """
    data     = request.json or {}
    phone    = data.get('phone', '').strip()
    nickname = data.get('nickname', '').strip()
    password = data.get('password', '').strip()
    admin_secret = data.get('admin_secret', '').strip()

    # 校验密钥
    expected_secret = current_app.config.get('ADMIN_SECRET_KEY', '')
    if not expected_secret or expected_secret.startswith('change-me'):
        return error('系统未配置超管密钥，请联系开发人员', 500, 500)
    if not admin_secret or admin_secret != expected_secret:
        return error('超管密钥错误，无权限注册物业管理员', 403, 403)

    # 校验参数
    if not phone:
        return error('手机号不能为空')
    if not password or len(password) < 6:
        return error('密码不能少于 6 位')

    if User.query.filter_by(phone=phone).first():
        return error('该手机号已注册')

    user = User(
        phone=phone,
        nickname=nickname or f'物业{phone[-4:]}',
        role='property'
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()

    return success({
        'id':       user.id,
        'phone':    user.phone,
        'nickname': user.nickname,
        'role':     user.role
    }, '物业管理员注册成功')


@auth_bp.delete('/delete-account')
@jwt_required()
def delete_account():
    user_id = current_user_id()
    user = User.query.get(user_id)
    if not user:
        return error('用户不存在', 404, 404)
    db.session.delete(user)
    db.session.commit()
    return success(message='账户已注销')


@auth_bp.post('/refresh')
@jwt_required(refresh=True)
def refresh():
    user_id = current_user_id()
    access_token = create_access_token(identity=user_id)
    return success({'access_token': access_token})


@auth_bp.post('/logout')
@jwt_required()
def logout():
    # 无状态 JWT，客户端删除 Token 即可
    return success(message='已退出登录')


@auth_bp.put('/profile')
@jwt_required()
def update_profile():
    data     = request.json or {}
    nickname = data.get('nickname', '').strip()
    avatar   = data.get('avatar', '').strip()

    user_id = current_user_id()
    user = User.query.get(user_id)
    if not user:
        return error('用户不存在', 404, 404)

    if nickname:
        if len(nickname) > 20:
            return error('昵称不能超过 20 个字符')
        user.nickname = nickname
    if avatar:
        user.avatar = avatar

    db.session.commit()
    return success(user.to_dict(), '更新成功')
