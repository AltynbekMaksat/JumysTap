from rest_framework_simplejwt.authentication import JWTAuthentication

from settings.language import activate_request_language


class UserLanguageJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        result = super().authenticate(request)
        if result is not None:
            activate_request_language(request, result[0])
        return result
