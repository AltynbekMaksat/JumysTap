from typing import Any

from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.request import Request
from rest_framework.views import APIView

class IsEmployerOrReadOnly(BasePermission):
    """
    Custom permission to allow only employers to create or modify vacancies.
    """

    def has_permission(self, request: Request, view: APIView) -> bool:
        if request.method in SAFE_METHODS:
            return True

        user = request.user
        return bool(
            user and user.is_authenticated and (getattr(user, "role", None) == "employer" or user.is_staff)
        )

class IsVacancyCompanyOwnerOrReadOnly(BasePermission):
    message = "Only the company owner or admin can modify this vacancy."

    def has_permission(self, request:  Request, view: APIView) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(
            self,
            request: Request,
            view: APIView,
            obj: Any,
    )  -> bool:
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        return bool(
            user and user.is_authenticated and (obj.company.owner_id == user.id or user.is_staff)
        )
class IsAdminOrReadOnly(BasePermission):
    message = "Only administrators can create, update, or delete job categories."

    def has_object_permission(self, request: Request, view: APIView) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)

    def has_permission(
            self,
            request: Request,
            view: APIView,
            obj: Any,
    ) -> bool:
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
