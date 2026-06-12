"""
PyJWT 2.x 默认校验 sub 必须为 str；旧版 Flask-JWT 曾把整数 user id 写入 sub，解码会失败并返回 422。
在 verify_sub=False 下仍校验签名与 exp；身份在业务层由 current_user_id() 转为 int。
"""
from hmac import compare_digest

import jwt
from flask_jwt_extended.exceptions import CSRFError, JWTDecodeError


def _decode_jwt_compat(
    algorithms,
    allow_expired,
    audience,
    csrf_value,
    encoded_token,
    identity_claim_key,
    issuer,
    leeway,
    secret,
    verify_aud,
):
    options = {'verify_aud': verify_aud, 'verify_sub': False}
    if allow_expired:
        options['verify_exp'] = False

    decoded_token = jwt.decode(
        encoded_token,
        secret,
        algorithms=algorithms,
        audience=audience,
        issuer=issuer,
        leeway=leeway,
        options=options,
    )

    if identity_claim_key not in decoded_token:
        raise JWTDecodeError('Missing claim: {}'.format(identity_claim_key))

    if 'type' not in decoded_token:
        decoded_token['type'] = 'access'

    if 'fresh' not in decoded_token:
        decoded_token['fresh'] = False

    if 'jti' not in decoded_token:
        decoded_token['jti'] = None

    if csrf_value:
        if 'csrf' not in decoded_token:
            raise JWTDecodeError('Missing claim: csrf')
        if not compare_digest(decoded_token['csrf'], csrf_value):
            raise CSRFError('CSRF double submit tokens do not match')

    return decoded_token


def apply():
    import flask_jwt_extended.tokens as tokens_mod

    tokens_mod._decode_jwt = _decode_jwt_compat
