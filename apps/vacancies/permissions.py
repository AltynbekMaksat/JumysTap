from typing import Any

from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from .language import translate_message


class IsEmployerOrReadOnly(BasePermission):
    message = "Only employers or administrators can create vacancies."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if request.method in SAFE_METHODS:
            return True

        self.message = translate_message(request, "vacancy_employer_only")
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (getattr(user, "role", None) == "employer" or user.is_staff)
        )


class IsVacancyCompanyOwnerOrReadOnly(BasePermission):
    message = "Only the company owner or an administrator can modify this vacancy."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if request.method in SAFE_METHODS:
            return True
        self.message = translate_message(request, "vacancy_owner_only")
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(
        self,
        request: Request,
        view: APIView,
        obj: Any,
    ) -> bool:
        if request.method in SAFE_METHODS:
            return True

        self.message = translate_message(request, "vacancy_owner_only")
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (obj.company.owner_id == user.id or user.is_staff)
        )


class IsAdminOrReadOnly(BasePermission):
    message = "Only administrators can create, update, or delete job categories."

    def has_permission(self, request: Request, view: APIView) -> bool:
        if request.method in SAFE_METHODS:
            return True
        self.message = translate_message(request, "category_admin_only")
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)

    def has_object_permission(
        self,
        request: Request,
        view: APIView,
        obj: Any,
    ) -> bool:
        if request.method in SAFE_METHODS:
            return True
        self.message = translate_message(request, "category_admin_only")
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)