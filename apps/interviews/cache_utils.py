from base.cache import bump_version as _bump, get_version as _get_version, namespaced_key

from django.conf import settings

from settings.language import get_requested_language
from base.cache import access_scope, cached_response

DETAIL_TTL = getattr(settings, "INTERVIEW_CACHE_TIMEOUT", 120)
LIST_TTL = getattr(settings, "INTERVIEW_LIST_CACHE_TIMEOUT", 60)

GLOBAL_VERSION_KEY = "interviews:version:global"


make_cache_key = namespaced_key('interviews')

def user_version_key(user_id):
    return f"interviews:version:user:{user_id}"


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
            _get_version("interviews:related:version"),
            get_requested_language(request),
            access_scope(user),
            request.build_absolute_uri() if hasattr(request, "build_absolute_uri") else request.get_full_path(),
            *extra,
        )

    def cache_response(self, key, timeout, callback):
        return cached_response(key, timeout, callback)
