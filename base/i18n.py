from django.conf import settings
from django.utils import translation
from django.utils.cache import patch_vary_headers
from django.utils.translation.trans_real import parse_accept_lang_header

ALIASES = {"kz": "kk"}


def normalize_language(value):
    """'ru-RU', 'RU', 'kz' -> supported code, otherwise None."""
    if not value:
        return None
    code = str(value).strip().lower().replace("_", "-").split("-")[0]
    code = ALIASES.get(code, code)
    return code if code in dict(settings.LANGUAGES) else None

def current_language():
    return normalize_language(translation.get_language()) or "en"


def render_text(text, language=None, **params):
    with translation.override(normalize_language(language) or current_language()):
        result = str(text)
    return result.format(**params) if params else result


def user_language(user):
    """Saved language, or the default. Use for emails and background jobs."""
    return (
        normalize_language(getattr(user, "preferred_language", None))
        or normalize_language(settings.LANGUAGE_CODE)
        or "en"
    )


def get_requested_language(request, user=None):
    """?lang > user.preferred_language > Accept-Language > default."""
    lang = normalize_language(request.GET.get("lang"))
    if lang:
        return lang

    user = user or getattr(request, "user", None)
    if user is not None and user.is_authenticated:
        lang = normalize_language(getattr(user, "preferred_language", None))
        if lang:
            return lang

    header = request.META.get("HTTP_ACCEPT_LANGUAGE", "")
    for code, _quality in parse_accept_lang_header(header):
        lang = normalize_language(code)
        if lang:
            return lang

    return normalize_language(settings.LANGUAGE_CODE) or "en"


def activate_request_language(request, user=None):
    lang = get_requested_language(request, user)
    translation.activate(lang)
    request.LANGUAGE_CODE = lang
    return lang


class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        activate_request_language(request)
        try:
            response = self.get_response(request)
            response.headers["Content-Language"] = request.LANGUAGE_CODE
            patch_vary_headers(response, ["Accept-Language"])
            return response
        finally:
            translation.deactivate()