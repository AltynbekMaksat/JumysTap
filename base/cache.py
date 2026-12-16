import hashlib
import json
import logging
from functools import partial
from typing import Callable

from django.core.cache import cache
from redis.exceptions import RedisError
from rest_framework.response import Response

logger = logging.getLogger(__name__)
CACHE_ERRORS = (RedisError, OSError)


def make_cache_key(namespace: str, prefix: str, *parts: object) -> str:
    raw = json.dumps(parts, ensure_ascii=False, separators=(',', ':'), default=str)
    digest = hashlib.sha256(raw.encode('utf-8')).hexdigest()
    return f'{namespace}:{prefix}:{digest}'


def namespaced_key(namespace: str) -> Callable[..., str]:
    return partial(make_cache_key, namespace)


def get_version(key: str) -> int:
    cache.add(key, 1, timeout=None)
    return cache.get(key, 1)


def bump_version(key: str) -> int:
    for _ in range(3):
        cache.add(key, 1, timeout=None)
        try:
            return cache.incr(key)
        except ValueError:
            continue
    raise RuntimeError(f'Could not increment cache version: {key}')


def access_scope(user) -> tuple:
    return (getattr(user, 'pk', None), getattr(user, 'role', None),
            getattr(user, 'is_staff', False), getattr(user, 'is_superuser', False))


def cached_response(key: str, timeout: int, callback: Callable[[], Response]) -> Response:
    try:
        data = cache.get(key)
    except CACHE_ERRORS:
        logger.warning('Cache read failed', exc_info=True)
        data = None
    if data is not None:
        response = Response(data)
        response['X-Cache'] = 'HIT'
        return response
    response = callback()
    if response.status_code == 200:
        try:
            cache.set(key, response.data, timeout)
        except CACHE_ERRORS:
            logger.warning('Cache write failed', exc_info=True)
    response['X-Cache'] = 'MISS'
    return response
