from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.users.models import Role


def get_interview(obj):
    """Accept an Interview or anything with an '.interview'. """
    return getattr(obj, "interview", None) or obj


def is_interview_employer(user, obj) -> bool:
    interview = get_interview(obj)
    return interview.application.vacancy.company.owner_id == user.pk


def is_interview_job_seeker(user, obj) -> bool:
    interview = get_interview(obj)
    return interview.application.user_id == user.pk


class IsEmployer(BasePermission): 
    """ROle check only the user is an authenticated employer. """
    message="Only employers are able to access this resource"

    def has_permission(self, request, view) -> bool:
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role==Role.EMPLOYER
        )

class IsInterviewEmployer(IsEmployer):
    """Employer who owns the company of the interiew's vacancy."""

    message = "Only the employer who owns this vacancy can do this."

    def has_object_permission(self, request, view, obj) -> bool:
        return is_interview_employer(request.user, obj)


class IsInterviewJobSeeker(BasePermission):
    """Job Seeker who is the applicant of this interview."""

    message="Only the invited job seeker can do this."

    def has_permission(self, request, view):
        return bool(
            request.user 
            and request.user.is_authenticated
            and request.user.role==Role.JOB_SEEKER
        )

    def has_object_permission(self, request, view, obj) -> bool:
        return is_interview_job_seeker(request.user, obj)


class IsInterviewParticipant(BasePermission):
    """Owning employer or invited job seeker. Staff may read but never modify."""

    message = "You are not a participant of this interview."

    def has_permission(self, request, view) -> bool:
        return bool(request.user and request.user.is_authenticated)

    def has_object_permission(self, request, view, obj) -> bool:
        user = request.user
        if user.is_staff and request.method in SAFE_METHODS:
            return True

        if user.role == Role.EMPLOYER:
            return is_interview_employer(user, obj)
        if user.role == Role.JOB_SEEKER:
            return is_interview_job_seeker(user, obj)
        return False