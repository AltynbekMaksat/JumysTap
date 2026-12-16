from rest_framework.permissions import SAFE_METHODS, BasePermission

from apps.users.models import Role
from .models import ApplicationStatus
from .language import t

EDITABLE_STATUSES = {ApplicationStatus.APPLIED}
WITHDRAWABLE_STATUSES = {ApplicationStatus.APPLIED, ApplicationStatus.REJECTED}


def is_job_seeker(user) -> bool:
    return user.is_authenticated and user.role == Role.JOB_SEEKER


def is_employer(user) -> bool:
    return user.is_authenticated and user.role == Role.EMPLOYER


def owns_vacancy(user, application) -> bool:
    return application.vacancy.company.owner_id == user.pk


class ResumePermission(BasePermission):
    @property
    def message(self):
        return t("resume_seekers_only")

    def has_permission(self, request, view) -> bool:
        user = request.user
        if is_job_seeker(user):
            return True
        return is_employer(user) and request.method in SAFE_METHODS

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if obj.user_id == user.pk:
            return True
        if is_employer(user) and request.method in SAFE_METHODS:
            return obj.applications.filter(
                vacancy__company__owner=user
            ).exists()
        return False


class ResumeItemPermission(BasePermission):
    @property
    def message(self):
        return t("resume_own_data_only")

    def has_permission(self, request, view) -> bool:
        return is_job_seeker(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        return obj.resume.user_id == request.user.pk


class ApplicationPermission(BasePermission):
    def has_permission(self, request, view) -> bool:
        user = request.user
        if not user.is_authenticated:
            return False
        if view.action == "create":
            self.message = t("apply_seekers_only")
            return is_job_seeker(user)
        return True

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if request.method in SAFE_METHODS:
            self.message = t("no_access_application")
            return (
                obj.user_id == user.pk
                or owns_vacancy(user, obj)
                or user.is_staff
            )
        if obj.user_id != user.pk:
            self.message = t("applicant_only")
            return False
        if view.action == "destroy":
            self.message = (
                t("cannot_withdraw")
            )
            return obj.status in WITHDRAWABLE_STATUSES
        self.message = t("edit_before_viewed")
        return obj.status in EDITABLE_STATUSES


class CanChangeApplicationStatus(BasePermission):
    def has_permission(self, request, view) -> bool:
        self.message = t("status_employers_only")
        return is_employer(request.user)

    def has_object_permission(self, request, view, obj) -> bool:
        self.message = (
            t("status_vacancy_owner_only")
        )
        return owns_vacancy(request.user, obj)
