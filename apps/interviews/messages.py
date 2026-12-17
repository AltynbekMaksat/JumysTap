"""Interview translations (en / ru / kk).

translate(request, key) -> API responses (language taken from the request)
render(language, key)   -> notifications (language taken from the recipient)
"""
from django.utils.translation import pgettext_lazy

from base.i18n import current_language, render_text, user_language


MESSAGES = {
    'must_be_future': pgettext_lazy('apps.interviews.messages.MESSAGES.must_be_future', 'Interview must be in the future.'),
    'end_after_start': pgettext_lazy('apps.interviews.messages.MESSAGES.end_after_start', 'End time must be after start time.'),
    'overlap': pgettext_lazy('apps.interviews.messages.MESSAGES.overlap', 'This candidate already has an interview at that time.'),
    'link_required': pgettext_lazy('apps.interviews.messages.MESSAGES.link_required', 'Meeting link is required for online interviews.'),
    'location_required': pgettext_lazy('apps.interviews.messages.MESSAGES.location_required', 'Location is required for offline interviews.'),
    'only_scheduled_editable': pgettext_lazy('apps.interviews.messages.MESSAGES.only_scheduled_editable', 'Only scheduled interviews can be changed.'),
    'schedule_own_only': pgettext_lazy('apps.interviews.messages.MESSAGES.schedule_own_only', 'You can only schedule interviews for your own vacancies.'),
    'vacancy_inactive': pgettext_lazy('apps.interviews.messages.MESSAGES.vacancy_inactive', 'This vacancy is no longer active.'),
    'not_shortlisted': pgettext_lazy('apps.interviews.messages.MESSAGES.not_shortlisted', 'Only shortlisted candidates can be invited to an interview.'),
    'feedback_own_only': pgettext_lazy('apps.interviews.messages.MESSAGES.feedback_own_only', 'You can only record results for your own interviews.'),
    'feedback_add_own_only': pgettext_lazy('apps.interviews.messages.MESSAGES.feedback_add_own_only', 'You can only add feedback to your own interviews.'),
    'feedback_completed_only': pgettext_lazy('apps.interviews.messages.MESSAGES.feedback_completed_only', 'Feedback can only be added to completed interviews.'),
    'feedback_exists': pgettext_lazy('apps.interviews.messages.MESSAGES.feedback_exists', 'Feedback already exists for this interview.'),
    'not_scheduled': pgettext_lazy('apps.interviews.messages.MESSAGES.not_scheduled', 'Interview is not in scheduled status.'),
    'not_started': pgettext_lazy('apps.interviews.messages.MESSAGES.not_started', 'Interview has not started yet.'),
    'cannot_delete_completed': pgettext_lazy('apps.interviews.messages.MESSAGES.cannot_delete_completed', 'Completed interviews cannot be deleted.'),
    'perm_employer_only': pgettext_lazy('apps.interviews.messages.MESSAGES.perm_employer_only', 'Only employers are able to access this resource.'),
    'perm_owner_only': pgettext_lazy('apps.interviews.messages.MESSAGES.perm_owner_only', 'Only the employer who owns this vacancy can do this.'),
    'perm_seeker_only': pgettext_lazy('apps.interviews.messages.MESSAGES.perm_seeker_only', 'Only the invited job seeker can do this.'),
    'perm_not_participant': pgettext_lazy('apps.interviews.messages.MESSAGES.perm_not_participant', 'You are not a participant of this interview.'),
    'status_scheduled': pgettext_lazy('apps.interviews.messages.MESSAGES.status_scheduled', 'Scheduled'),
    'status_completed': pgettext_lazy('apps.interviews.messages.MESSAGES.status_completed', 'Completed'),
    'status_cancelled': pgettext_lazy('apps.interviews.messages.MESSAGES.status_cancelled', 'Cancelled'),
    'type_online': pgettext_lazy('apps.interviews.messages.MESSAGES.type_online', 'Online'),
    'type_offline': pgettext_lazy('apps.interviews.messages.MESSAGES.type_offline', 'Offline'),
    'type_phone': pgettext_lazy('apps.interviews.messages.MESSAGES.type_phone', 'Phone'),
    'notify_scheduled_subject': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_scheduled_subject', 'Interview invitation'),
    'notify_scheduled_body': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_scheduled_body', 'An interview is scheduled for {when}.'),
    'notify_rescheduled_subject': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_rescheduled_subject', 'Interview rescheduled'),
    'notify_rescheduled_body': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_rescheduled_body', 'The interview was moved from {old} to {when}.'),
    'notify_cancelled_subject': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_cancelled_subject', 'Interview cancelled'),
    'notify_cancelled_body': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_cancelled_body', 'The interview planned for {when} was cancelled.'),
    'notify_reminder_subject': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_reminder_subject', 'Interview reminder'),
    'notify_reminder_body': pgettext_lazy('apps.interviews.messages.MESSAGES.notify_reminder_body', 'Reminder: your interview starts at {when}.'),
}


def render(language, key, **params):
    """Text for an explicit language; falls back to English."""
    return render_text(MESSAGES[key], language or "en", **params)


def translate(request, key, **params):
    """Text in the active language; request is kept for existing calls."""
    return translate_active(key, **params)


def translate_active(key, **params):
    """Text in Django's active language."""
    return render(current_language(), key, **params)