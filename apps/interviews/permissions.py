from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.users.models import Role

from .messages import translate


class TranslatedDenyMixin:
    """DRF reads 'permission.message' after a check fails, so set it first."""

    def deny(self, request, key) -> bool:
        self.message = translate(request, key)
        return False

    
def get_interview(obj):
    """Accept an Interview or anything with an '.interview'. """
    return getattr(obj, "interview", None) or obj


def is_interview_employer(user, obj) -> bool:
    interview = get_interview(obj)
    return interview.application.vacancy.company.owner_id == user.pk


def is_interview_job_seeker(user, obj) -> bool:
    interview = get_interview(obj)
    return interview.application.user_id == user.pk


class IsEmployer(TranslatedDenyMixin, BasePermission): 
    """Role check only the user is an authenticated employer. """
    message="Only employers are able to access this resource"

    def has_permission(self, request, view) -> bool:
        user = request.user
        if user and user.is_authenticated and user.role == Role.EMPLOYER:
            return True
        return self.deny(request, "perm_employer_only")


class IsInterviewEmployer(IsEmployer):
    """Employer who owns the company of the interiew's vacancy."""

    message = "Only the employer who owns this vacancy can do this."

    def has_object_permission(self, request, view, obj) -> bool:
        if is_interview_employer(request.user, obj):
            return True
        return self.deny(request, "perm_owner_only")


class IsInterviewJobSeeker(TranslatedDenyMixin, BasePermission):
    """Job Seeker who is the applicant of this interview."""

    message="Only the invited job seeker can do this."

    def has_permission(self, request, view):
        user = request.user
        if user and user.is_authenticated and user.role == Role.JOB_SEEKER:
            return True
        return self.deny(request, "perm_seeker_only")

    def has_object_permission(self, request, view, obj) -> bool:
        if is_interview_job_seeker(request.user, obj):
            return True
        return self.deny(request, "perm_seeker_only")


class IsInterviewParticipant(TranslatedDenyMixin,BasePermission):
    """Owning employer or invited job seeker. Staff may read but never modify."""

    message = "You are not a participant of this interview."

    def has_permission(self, request, view) -> bool:
        if request.user and request.user.is_authenticated:
            return True
        return self.deny(request, "perm_not_participant")

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        allowed = False
        if user.is_staff and request.method in SAFE_METHODS:
            allowed = True
        elif user.role == Role.EMPLOYER:
            allowed = is_interview_employer(user, obj)
        elif user.role == Role.JOB_SEEKER:
            allowed = is_interview_job_seeker(user, obj)
        return allowed or self.deny(request, "perm_not_participant")

