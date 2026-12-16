from base.cache import bump_version as _increment, get_version, namespaced_key

from django.conf import settings

APPLICATION_TTL = getattr(settings, "APPLICATION_CACHE_TIMEOUT", 300)
ALL_VERSION_KEY = "applications:version:all"


make_cache_key = namespaced_key('applications')

def _version_key(user_id):
    return f"applications:version:user:{user_id}"


def get_user_version(user):
    if user.is_staff:
        return get_version(ALL_VERSION_KEY)
    return get_version(_version_key(user.pk))


def invalidate_users(*user_ids):
    for user_id in {uid for uid in user_ids if uid}:
        _increment(_version_key(user_id))
    _increment(ALL_VERSION_KEY)


def invalidate_application(application):
    invalidate_users(
        application.user_id,
        application.vacancy.company.owner_id,
    )
