"""
Redis 客户端封装
"""
import json
import redis
from flask import current_app


def get_redis():
    return redis.from_url(current_app.config['REDIS_URL'], decode_responses=True)


class RedisClient:
    """简单封装，支持 JSON 序列化"""

    def __init__(self):
        self._client = None

    def _get(self):
        if self._client is None:
            self._client = redis.from_url(current_app.config['REDIS_URL'], decode_responses=True)
        return self._client

    def set_json(self, key, value, ttl=None):
        self._get().set(key, json.dumps(value), ex=ttl)

    def get_json(self, key):
        raw = self._get().get(key)
        return json.loads(raw) if raw else None

    def delete(self, key):
        self._get().delete(key)

    def exists(self, key):
        return self._get().exists(key)

    def set(self, key, value, ttl=None):
        self._get().set(key, value, ex=ttl)

    def get(self, key):
        return self._get().get(key)

    def incr(self, key):
        return self._get().incr(key)

    def expire(self, key, ttl):
        self._get().expire(key, ttl)

    def lpush(self, key, *values):
        self._get().lpush(key, *values)

    def lrange(self, key, start, end):
        return self._get().lrange(key, start, end)

    def ltrim(self, key, start, end):
        self._get().ltrim(key, start, end)


redis_client = RedisClient()
