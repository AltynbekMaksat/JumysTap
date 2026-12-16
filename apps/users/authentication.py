from rest_framework_simplejwt.authentication import JWTAuthentication

from base.i18n import activate_request_language


class UserLanguageJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)

        if result is None:
            return None

        user, validated_token = result
        activate_request_language(request._request, user)

        return user, validated_token