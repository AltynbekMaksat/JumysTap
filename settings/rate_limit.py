
import time
from functools import wraps

from django.core.cache import cache
from django.utils.translation import gettext as _
from rest_framework.exceptions import Throttled


_UNSET = object()

VALID_IDENTITY_SCOPES = {
    "user",
    "ip",
    "user_or_ip",
}


def _get_identity(request, identity_scope):
    user = getattr(request, "user", None)
    is_authenticated = getattr(user, "is_authenticated", False)

    ip_address = request.META.get("REMOTE_ADDR", "unknown")

    if identity_scope == "user":
        if is_authenticated:
            return f"user:{user.pk}"
        return "user:anonymous"

    if identity_scope == "ip":
        return f"ip:{ip_address}"

    if identity_scope == "user_or_ip":
        if is_authenticated:
            return f"user:{user.pk}"
        return f"ip:{ip_address}"

    raise ValueError("Invalid identity_scope")


def _increment_counter(key, timeout):
    for _ in range(3):
        if cache.add(key, 1, timeout=timeout):
            return 1

        try:
            return cache.incr(key)
        except ValueError:
            continue

    raise RuntimeError("Could not safely increment rate limit counter")


def _check_limit(identity, scope, limit, period):
    current_time = time.time()
    window = int(current_time // period)

    key = (
        f"rate-limit:{scope}:{identity}:"
        f"{period}:{window}"
    )

    count = _increment_counter(
        key=key,
        timeout=period + 1,
    )

    if count > limit:
        wait = period - (current_time % period)

        raise Throttled(
            wait=wait,
            detail=_("Too many requests. Try again later."),
        )


def rate_limit(
    limit=_UNSET,
    period=_UNSET,
    scope="default",
    *,
    identity_scope="user_or_ip",
    per_second=None,
    per_minute=None,
):
    """
    Reusable Redis-based rate limiting decorator.

    scope:
        Endpoint-specific counter namespace.

    identity_scope:
        user, ip or user_or_ip.

    limit and period:
        Legacy custom limit and period.

    per_second and per_minute:
        Optional additional request limits.
    """
    if identity_scope not in VALID_IDENTITY_SCOPES:
        raise ValueError(
            "identity_scope must be user, ip or user_or_ip"
        )

    # Preserve the previous default: 100 requests per hour.
    if limit is _UNSET and period is _UNSET:
        if per_second is None and per_minute is None:
            limit = 100
            period = 3600
        else:
            limit = None
            period = None
    else:
        if limit is _UNSET:
            limit = 100

        if period is _UNSET:
            period = 3600

    limits = []

    if limit is not None and period is not None:
        limits.append((limit, period))

    if per_second is not None:
        limits.append((per_second, 1))

    if per_minute is not None:
        limits.append((per_minute, 60))

    for request_limit, request_period in limits:
        if request_limit < 1 or request_period < 1:
            raise ValueError("Rate limits must be positive")

    def decorator(view_method):
        @wraps(view_method)
        def wrapper(*args, **kwargs):
            if len(args) >= 2 and hasattr(args[1], "META"):
                request = args[1]
            elif args and hasattr(args[0], "META"):
                request = args[0]
            else:
                raise TypeError(
                    "Could not find request argument"
                )

            identity = _get_identity(
                request,
                identity_scope,
            )

            for request_limit, request_period in limits:
                _check_limit(
                    identity=identity,
                    scope=scope,
                    limit=request_limit,
                    period=request_period,
                )

            return view_method(*args, **kwargs)

        return wrapper

    return decorator
