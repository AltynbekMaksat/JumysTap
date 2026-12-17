from django.conf import settings
from django.core.cache import cache
from django.utils import translation
from rest_framework_simplejwt.authentication import JWTAuthentication


class UserLanguageJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)

        if result is None:
            return None

        user, validated_token = result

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

        translation.activate(language)
        request._request.LANGUAGE_CODE = language

        return user, validated_token