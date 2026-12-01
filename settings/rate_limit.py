from functools import wraps

from django.core.cache import cache
from rest_framework.exceptions import Throttled


def rate_limit(limit=100, period=3600, scope="default"):
    """Fixed-window rate limit using the shared Django cache."""
    if limit < 1 or period < 1:
        raise ValueError("limit and period must be positive")

    def decorator(view_method):
        @wraps(view_method)
        def wrapper(view, request, *args, **kwargs):
            user = request.user

            if user.is_authenticated:
                identity = f"user:{user.pk}"
            else:
                identity = f"ip:{request.META.get('REMOTE_ADDR', 'unknown')}"

            key = f"rate-limit:{scope}:{identity}"

            if cache.add(key, 1, timeout=period):
                count = 1
            else:
                try:
                    count = cache.incr(key)
                except ValueError:
                    cache.add(key, 1, timeout=period)
                    count = cache.incr(key)

            if count > limit:
                raise Throttled(
                    wait=period,
                    detail="Too many requests. Try again later.",
                )

            return view_method(view, request, *args, **kwargs)

        return wrapper

    return decorator
