from django.conf import settings
from django.core.cache import cache
from django.utils import translation
from django.utils.cache import patch_vary_headers
from redis.exceptions import RedisError

SUPPORTED_LANGUAGES = ('en', 'ru', 'kk')
DEFAULT_LANGUAGE = 'en'


def normalize_language(value: str | None) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    code = value.strip().lower().replace('_', '-').split('-')[0]
    return code if code in SUPPORTED_LANGUAGES else None


def render_message(
    message: str,
    language: str | None = None,
    **params: object,
) -> str:
    if language is None:
        text = translation.gettext(message)
    else:
        with translation.override(normalize_language(language) or 'en'):
            text = translation.gettext(message)
    return text.format(**params) if params else text

def language_from_request(request) -> str | None:
    if request is None:
        return None
    params = getattr(request, 'query_params', getattr(request, 'GET', {}))
    explicit = normalize_language(params.get('lang'))
    if explicit:
        return explicit
    candidates = []
    for item in getattr(request, 'META', {}).get('HTTP_ACCEPT_LANGUAGE', '').split(','):
        code, _, quality = item.partition(';')
        try:
            weight = float(quality.strip()[2:]) if quality.strip().startswith('q=') else 1.0
        except ValueError:
            continue
        lang = normalize_language(code)
        if lang and 0 < weight <= 1:
            candidates.append((weight, lang))
    return max(candidates, key=lambda item: item[0])[1] if candidates else None


def user_language(user) -> str:
    return normalize_language(getattr(user, 'preferred_language', None)) or settings.LANGUAGE_CODE


def get_user_preferred_language(user) -> str | None:
    if not getattr(user, 'is_authenticated', False):
        return None
    key = f'user_language:{user.pk}'
    try:
        language = normalize_language(cache.get(key))
        if language:
            return language
        language = user_language(user)
        cache.set(key, language, timeout=300)
        return language
    except (RedisError, OSError):
        return user_language(user)


def get_requested_language(request, user=None) -> str:
    if request is None:
        return current_language()
    if user is None:
        user = getattr(request, 'user', None)
    return (language_from_request(request)
            or get_user_preferred_language(user)
            or normalize_language(getattr(request, 'LANGUAGE_CODE', None))
            or settings.LANGUAGE_CODE)


def current_language() -> str:
    return normalize_language(translation.get_language()) or DEFAULT_LANGUAGE


def activate_request_language(request, user=None) -> str:
    language = get_requested_language(request, user)
    translation.activate(language)
    request.LANGUAGE_CODE = language
    if hasattr(request, '_request'):
        request._request.LANGUAGE_CODE = language
    return language


class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        language = get_requested_language(request)
        with translation.override(language):
            request.LANGUAGE_CODE = language
            response = self.get_response(request)
            response['Content-Language'] = request.LANGUAGE_CODE
            patch_vary_headers(response, ('Accept-Language', 'Authorization', 'Cookie'))
            return response


class UserLanguageMixin:
    def perform_authentication(self, request):
        super().perform_authentication(request)
        activate_request_language(request)

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response['Content-Language'] = current_language()
        return response
