import hashlib

from django.conf import settings
from django.core.cache import cache

from apps.companies.language import get_requested_language

DETAIL_TTL = getattr(settings, "INTERVIEW_CACHE_TIMEOUT", 120)
LIST_TTL = getattr(settings, "INTERVIEW_LIST_CACHE_TIMEOUT", 60)

GLOBAL_VERSION_KEY = "interviews:version:global"


def user_version_key(user_id):
    return f"interviews:version:user:{user_id}"


def make_cache_key(prefix, *parts):
    raw = ":".join(str(part) for part in parts)
    digest = hashlib.sha256(raw.encode()).hexdigest()[:20]
    return f"interviews:{prefix}:{digest}"


def _get_version(key):
    cache.add(key, 1, timeout=None)
    return cache.get(key, 1)


def _bump(key):
    cache.add(key, 1, timeout=None)
    try:
        return cache.incr(key)
    except ValueError:
        cache.add(key, 1, timeout=None)
        return cache.incr(key)


def get_cache_version(user):
    """Staff see every interview, so they follow the global version.
    Everyone follows their own version, which is bumped only when an interview
    tey take part in changes."""
    if user.is_staff:
        return _get_version(GLOBAL_VERSION_KEY)
    return _get_version(user_version_key(user.pk))


def invalidate_interview_cache(*user_ids):
    """Invalidate the given users' cached interviews, and staff's"""
    _bump(GLOBAL_VERSION_KEY)
    for user_id in {uid for uid in user_ids if uid is not None}:
        _bump(user_version_key(user_id))


class InterviewCacheMixin:
    def interview_cache_key(self, prefix, *extra):
        request = self.request
        user = request.user
        return make_cache_key(
            prefix,
            get_cache_version(user),
            get_requested_language(request),
            user.pk,
            request.get_full_path(),
            *extra,
        )

    def cache_response(self, key, timeout, callback):
        data = cache.get(key)
        if data is not None:
            from rest_framework.response import Response
            return Response(data)

        response = callback()
        if response.status_code == 200:
            cache.set(key, response.data, timeout)
        return response