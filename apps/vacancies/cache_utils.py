from base.cache import bump_version as _increment_version, get_version as _get_version, namespaced_key
from typing import Optional

from django.conf import settings

VACANCY_TTL = getattr(settings, "VACANCY_CACHE_TIMEOUT", 300)
CATEGORY_TTL = getattr(settings, "JOB_CATEGORY_CACHE_TIMEOUT", 600)


make_cache_key = namespaced_key('vacancies')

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
    _increment_version("vacancies:categories:version")


def invalidate_category_cache() -> None:
    _increment_version("vacancies:categories:version")
    _increment_version("vacancies:list:version")
    _increment_version("vacancies:related:version")