import hashlib

from django.conf import settings
from django.core.cache import cache

COMPANY_TTL = getattr(settings, "COMPANY_CACHE_TIMEOUT", 300)
REVIEW_TTL = getattr(settings, "COMPANY_REVIEW_CACHE_TIMEOUT", 120)


def make_cache_key(prefix, *parts):
    raw = ":".join(str(part) for part in parts)
    digest = hashlib.sha256(raw.encode()).hexdigest()[:20]
    return f"companies:{prefix}:{digest}"


def get_cache_version(company_id):
    key = f"companies:version:{company_id}"
    cache.add(key, 1, timeout=None)
    return cache.get(key, 1)


def _increment_version(key):
    cache.add(key, 1, timeout=None)
    try:
        return cache.incr(key)
    except ValueError:
        cache.add(key, 1, timeout=None)
        return cache.incr(key)


def invalidate_company_cache(company_id):
    return _increment_version(f"companies:version:{company_id}")


def invalidate_company_list_cache():
    return _increment_version("companies:list:version")
