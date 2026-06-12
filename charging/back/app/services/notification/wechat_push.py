"""
微信模板消息推送
"""
import requests
from flask import current_app
from app.utils.redis_client import redis_client


def _get_access_token():
    """获取微信 access_token（带缓存）"""
    cached = redis_client.get('wechat_access_token')
    if cached:
        return cached

    app_id  = current_app.config['WECHAT_APP_ID']
    secret  = current_app.config['WECHAT_APP_SECRET']
    url     = f'https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={app_id}&secret={secret}'
    resp    = requests.get(url, timeout=5).json()
    token   = resp.get('access_token')

    if token:
        redis_client.set('wechat_access_token', token, ttl=7000)

    return token


def push_alert_notification(user_id, alert):
    """
    推送预警通知到微信
    :param user_id: 用户 ID
    :param alert: Alert 实例
    """
    from app.models.user import User
    user = User.query.get(user_id)
    if not user or not user.wechat_openid:
        return

    token = _get_access_token()
    if not token:
        return

    template_id = current_app.config['WECHAT_TEMPLATE_ID']
    url = f'https://api.weixin.qq.com/cgi-bin/message/template/send?access_token={token}'

    data = {
        'touser':      user.wechat_openid,
        'template_id': template_id,
        'data': {
            'first':    {'value': f'设备 {alert.device_str_id} 触发{alert.type}预警', 'color': '#ff4d4f'},
            'keyword1': {'value': str(alert.trigger_value) + alert.unit},
            'keyword2': {'value': alert.created_at.strftime('%Y-%m-%d %H:%M:%S')},
            'remark':   {'value': alert.action or '请及时处理'}
        }
    }

    try:
        requests.post(url, json=data, timeout=5)
    except Exception as e:
        print(f'[WeChat] 推送失败: {e}')
