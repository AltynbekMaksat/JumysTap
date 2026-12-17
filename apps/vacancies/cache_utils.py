import hashlib
from typing import Optional

from django.conf import settings
from django.core.cache import cache

VACANCY_TTL = getattr(settings, "VACANCY_CACHE_TIMEOUT", 300)
CATEGORY_TTL = getattr(settings, "JOB_CATEGORY_CACHE_TIMEOUT", 600)


def make_cache_key(prefix: str, *parts) -> str:
    raw = ":".join(str(part) for part in parts)
    digest = hashlib.sha256(raw.encode()).hexdigest()[:20]
    return f"vacancies:{prefix}:{digest}"


def _get_version(key: str) -> int:
    try:
        cache.add(key, 1, timeout=None)
        return cache.get(key, 1)
    except Exception:
        return 1


def _increment_version(key: str) -> int:
    try:
        cache.add(key, 1, timeout=None)
        try:
            return cache.incr(key)
        except ValueError:
            cache.add(key, 1, timeout=None)
            return cache.incr(key)
    except Exception:
        return 1


def get_vacancy_version(vacancy_id: int) -> int:
    return _get_version(f"vacancies:version:{vacancy_id}")


def get_vacancy_list_version() -> int:
    return _get_version("vacancies:list:version")


def get_category_list_version() -> int:
    return _get_version("vacancies:categories:version")


def invalidate_vacancy_cache(vacancy_id: Optional[int] = None) -> None:
    if vacancy_id is not None:
        _increment_version(f"vacancies:version:{vacancy_id}")
    _increment_version("vacancies:list:version")


def invalidate_category_cache() -> None:
    _increment_version("vacancies:categories:version")
    _increment_version("vacancies:list:version")