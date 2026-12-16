from django.utils.translation import gettext_noop

from settings.language import (
    get_requested_language,
    render_message,
    user_language,
)


MESSAGES = {
    'must_be_future': gettext_noop('Interview must be in the future.'),
    'end_after_start': gettext_noop('End time must be after start time.'),
    'overlap': gettext_noop('This candidate already has an interview at that time.'),
    'link_required': gettext_noop('Meeting link is required for online interviews.'),
    'location_required': gettext_noop('Location is required for offline interviews.'),
    'only_scheduled_editable': gettext_noop('Only scheduled interviews can be changed.'),
    'schedule_own_only': gettext_noop('You can only schedule interviews for your own vacancies.'),
    'vacancy_inactive': gettext_noop('This vacancy is no longer active.'),
    'not_shortlisted': gettext_noop('Only shortlisted candidates can be invited to an interview.'),
    'feedback_own_only': gettext_noop('You can only record results for your own interviews.'),
    'feedback_add_own_only': gettext_noop('You can only add feedback to your own interviews.'),
    'feedback_completed_only': gettext_noop('Feedback can only be added to completed interviews.'),
    'feedback_exists': gettext_noop('Feedback already exists for this interview.'),
    'not_scheduled': gettext_noop('Interview is not in scheduled status.'),
    'not_started': gettext_noop('Interview has not started yet.'),
    'cannot_delete_completed': gettext_noop('Completed interviews cannot be deleted.'),
    'perm_employer_only': gettext_noop('Only employers are able to access this resource.'),
    'perm_owner_only': gettext_noop('Only the employer who owns this vacancy can do this.'),
    'perm_seeker_only': gettext_noop('Only the invited job seeker can do this.'),
    'perm_not_participant': gettext_noop('You are not a participant of this interview.'),
    'status_scheduled': gettext_noop('Scheduled'),
    'status_completed': gettext_noop('Completed'),
    'status_cancelled': gettext_noop('Cancelled'),
    'type_online': gettext_noop('Online'),
    'type_offline': gettext_noop('Offline'),
    'type_phone': gettext_noop('Phone'),
    'notify_scheduled_subject': gettext_noop('Interview invitation'),
    'notify_scheduled_body': gettext_noop('An interview is scheduled for {when}.'),
    'notify_rescheduled_subject': gettext_noop('Interview rescheduled'),
    'notify_rescheduled_body': gettext_noop('The interview was moved from {old} to {when}.'),
    'notify_cancelled_subject': gettext_noop('Interview cancelled'),
    'notify_cancelled_body': gettext_noop('The interview planned for {when} was cancelled.'),
    'notify_reminder_subject': gettext_noop('Interview reminder'),
    'notify_reminder_body': gettext_noop('Reminder: your interview starts at {when}.'),
}


def render(language: str | None, key: str, **params) -> str:
    return render_message(MESSAGES[key], language or "en", **params)


def translate(request, key: str, **params) -> str:
    return render(get_requested_language(request), key, **params)


def translate_active(key: str, **params) -> str:
    return render_message(MESSAGES[key], **params)
