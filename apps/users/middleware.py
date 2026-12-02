from django.conf import settings
from django.core.cache import cache
from django.utils import translation


class UserLanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)

        language = translation.get_language()

        if user and user.is_authenticated:
            cache_key = f"user_language:{user.pk}"

            language = cache.get(cache_key)

            if language is None:
                language = user.preferred_language

                cache.set(
                    cache_key,
                    language,
                    timeout=300,
                )

        available_languages = dict(settings.LANGUAGES)

        if language not in available_languages:
            language = settings.LANGUAGE_CODE

        with translation.override(language):
            request.LANGUAGE_CODE = language
            response = self.get_response(request)

        return response