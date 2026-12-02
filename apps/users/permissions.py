from django.utils.translation import gettext_lazy as _
from rest_framework.permissions import BasePermission

from .models import Role


class IsJobSeeker(BasePermission):
    message = _("Only job seekers can access this resource.")

    def has_permission(self, request, view) -> bool:
        return (
            request.user.is_authenticated
            and request.user.role == Role.JOB_SEEKER
        )


class IsOwnerOrAdmin(BasePermission):
    message = _("You can only access your own resources.")

    def has_permission(self, request, view) -> bool:
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user

        if user.is_staff:
            return True

        object_user = getattr(obj, "user", None)

        if object_user is not None:
            return object_user.pk == user.pk

        return getattr(obj, "pk", None) == user.pk