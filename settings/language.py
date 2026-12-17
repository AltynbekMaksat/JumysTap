from django.conf import settings
from django.utils import translation 
from django.utils.cache import patch_vary_headers

SUPPORTED_LANGUAGES = ("en", "ru", "kk")
DEFAULT_LANGUAGE = "en"

def normalize_language(value):
    if not value: 
        return None
    language = value.split(",")[0].split(";")[0].split("-")[0].strip().lower()
    return language if language in SUPPORTED_LANGUAGES else None

def language_from_request(request):
    return normalize_language(request.GET.get("lang")) or normalize_language(
        request.META.get("HTTP_ACCEPT_LANGUAGE")
    )

def user_language(user):
    return normalize_language(getattr(user, "prefered_language", None)) or (
        normalize_language(settings.LANGUAGE_CODE) or DEFAULT_LANGUAGE
    )

class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    def __call__(self, request):
        explicit = language_from_request(request)
        language = explicit or normalize_language(settings.LANGUAGE_CODE) or DEFAULT_LANGUAGE

        request.language_is_explicit = explicit is not None
        translation.activate(language)
        request.LANGUAGE_CODE = language    

        response = self.get_response(request)

        patch_vary_headers(response, ("Accept-Language",))
        response.headers.setdefault("Content-Language", translation.get_language())
        return response 

class UserLanguageMixin:
    def initial(self, request, *args, **kwargs):
        self.perform_authentication(request)

        if not getattr(request, "language_is_explicit", False):
            user = request.user 
            if user.is_authenticated:
                language = user_language(user)
                translation.activate(language)
                request.LANGUAGE_CODE = language
        super().initial(request, *args, **kwargs)
    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Content-Language"] = translation.get_language()
        return response