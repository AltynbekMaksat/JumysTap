from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from .language import translate_message


class IsEmployerOrReadOnly(BasePermission):
    message = "Only employers or administrators can create companies."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if request.method in SAFE_METHODS:
            return True

        self.message = translate_message(request, "company_employer_only")

        user = request.user

        return bool(
            user.is_authenticated and (user.role == "employer" or user.is_staff)
        )


class IsCompanyOwnerOrReadOnly(BasePermission):
    message = "Only the company owner or an administrator can edit this company."

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        if request.method in SAFE_METHODS:
            return True

        self.message = translate_message(request, "company_owner_only")

        user = request.user

        return bool(
            user.is_authenticated and (obj.owner_id == user.id or user.is_staff)
        )


class IsReviewAuthorOrReadOnly(BasePermission):
    message = "Only the review author or an administrator can edit this review."

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        if request.method in SAFE_METHODS:
            return True

        self.message = translate_message(request, "review_author_only")

        user = request.user

        return bool(user.is_authenticated and (obj.user_id == user.id or user.is_staff))
