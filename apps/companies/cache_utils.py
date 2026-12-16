from base.cache import bump_version as _increment_version, get_version, namespaced_key

from django.conf import settings

COMPANY_TTL = getattr(settings, "COMPANY_CACHE_TIMEOUT", 300)
REVIEW_TTL = getattr(settings, "COMPANY_REVIEW_CACHE_TIMEOUT", 120)


make_cache_key = namespaced_key('companies')

def get_cache_version(company_id):
    key = f"companies:version:{company_id}"
    return get_version(key)


def invalidate_company_cache(company_id):
    return _increment_version(f"companies:version:{company_id}")


def invalidate_company_list_cache():
    return _increment_version("companies:list:version")
