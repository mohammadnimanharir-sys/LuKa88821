"""
统一响应工具
"""
from flask import jsonify


def success(data=None, message='success', code=200):
    return jsonify({'code': code, 'message': message, 'data': data}), 200


def error(message='error', code=400, http_status=400):
    return jsonify({'code': code, 'message': message, 'data': None}), http_status


def paginate(items, total, page, page_size):
    return success({
        'items': items,
        'total': total,
        'page': page,
        'page_size': page_size
    })
