import hashlib

from django.conf import settings
from django.core.cache import cache

APPLICATION_TTL = getattr(settings, "APPLICATION_CACHE_TIMEOUT", 300)
ALL_VERSION_KEY = "applications:version:all"


def make_cache_key(prefix, *parts):
    raw = ":".join(str(part) for part in parts)
    digest = hashlib.sha256(raw.encode()).hexdigest()[:20]
    return f"applications:{prefix}:{digest}"


def _version_key(user_id):
    return f"applications:version:user:{user_id}"


def get_version(key):
    cache.add(key, 1, timeout=None)
    return cache.get(key, 1)


def get_user_version(user):
    if user.is_staff:
        return get_version(ALL_VERSION_KEY)
    return get_version(_version_key(user.pk))


def _increment(key):
    cache.add(key, 1, timeout=None)
    try:
        return cache.incr(key)
    except ValueError:
        cache.add(key, 1, timeout=None)
        return cache.incr(key)


def invalidate_users(*user_ids):
    for user_id in {uid for uid in user_ids if uid}:
        _increment(_version_key(user_id))
    _increment(ALL_VERSION_KEY)


def invalidate_application(application):
    invalidate_users(
        application.user_id,
        application.vacancy.company.owner_id,
    )
