from django.utils.translation import pgettext_lazy

from base.i18n import current_language, render_text

MESSAGES = {
    'end_before_start': pgettext_lazy('apps.applications.language.MESSAGES.end_before_start', 'End date cannot be earlier than start date.'),
    'cannot_move_record': pgettext_lazy('apps.applications.language.MESSAGES.cannot_move_record', 'You cannot move this record to another resume.'),
    'mail_reminder_subject': pgettext_lazy('apps.applications.language.MESSAGES.mail_reminder_subject', '{count} application(s) are waiting for your review'),
    'mail_reminder_body': pgettext_lazy('apps.applications.language.MESSAGES.mail_reminder_body', 'Hello, {name}!\n\nThese applications have been waiting for more than {hours} h:\n{lines}\n\nJumysTap'),
    'skill_name_empty': pgettext_lazy('apps.applications.language.MESSAGES.skill_name_empty', 'Skill name cannot be empty.'),
    'skill_exists': pgettext_lazy('apps.applications.language.MESSAGES.skill_exists', 'Skill with this name already exists.'),
    'skill_already_added': pgettext_lazy('apps.applications.language.MESSAGES.skill_already_added', 'This skill is already added to the resume.'),
    'title_empty': pgettext_lazy('apps.applications.language.MESSAGES.title_empty', 'Title cannot be empty.'),
    'too_many_requests': pgettext_lazy('apps.applications.language.MESSAGES.too_many_requests', 'Too many requests. Try again later'),
    'invalid_resume_id': pgettext_lazy('apps.applications.language.MESSAGES.invalid_resume_id', 'Invalid resume id.'),
    'translation_exists': pgettext_lazy('apps.applications.language.MESSAGES.translation_exists', 'This resume already has a translation into this language.'),
    'translation_same_language': pgettext_lazy('apps.applications.language.MESSAGES.translation_same_language', 'The translation language must differ from the resume language.'),
    'resume_seekers_only': pgettext_lazy('apps.applications.language.MESSAGES.resume_seekers_only', 'Only job seekers can manage resumes.'),
    'resume_own_data_only': pgettext_lazy('apps.applications.language.MESSAGES.resume_own_data_only', 'You can manage only your own resume data.'),
    'apply_seekers_only': pgettext_lazy('apps.applications.language.MESSAGES.apply_seekers_only', 'Only job seekers can apply for vacancies.'),
    'vacancy_inactive': pgettext_lazy('apps.applications.language.MESSAGES.vacancy_inactive', 'This vacancy is no longer active.'),
    'own_resume_only': pgettext_lazy('apps.applications.language.MESSAGES.own_resume_only', 'You can apply only with your own resume.'),
    'already_applied': pgettext_lazy('apps.applications.language.MESSAGES.already_applied', 'You have already applied for this vacancy.'),
    'status_same': pgettext_lazy('apps.applications.language.MESSAGES.status_same', "Application already has status '{status}'."),
    'status_transition': pgettext_lazy('apps.applications.language.MESSAGES.status_transition', "Cannot change status from '{current}' to '{new}'. Allowed: {allowed}."),
    'status_none': pgettext_lazy('apps.applications.language.MESSAGES.status_none', 'none'),
    'unknown_status': pgettext_lazy('apps.applications.language.MESSAGES.unknown_status', 'Unknown status.'),
    'vacancy_id_number': pgettext_lazy('apps.applications.language.MESSAGES.vacancy_id_number', 'Vacancy id must be a number.'),
    'company_id_number': pgettext_lazy('apps.applications.language.MESSAGES.company_id_number', 'Company id must be a number.'),
    'no_access_application': pgettext_lazy('apps.applications.language.MESSAGES.no_access_application', 'You do not have access to this application.'),
    'applicant_only': pgettext_lazy('apps.applications.language.MESSAGES.applicant_only', 'Only the applicant can change this application.'),
    'cannot_withdraw': pgettext_lazy('apps.applications.language.MESSAGES.cannot_withdraw', 'You cannot withdraw an application after an interview or a final decision.'),
    'edit_before_viewed': pgettext_lazy('apps.applications.language.MESSAGES.edit_before_viewed', 'You can edit the application only before it is viewed.'),
    'status_employers_only': pgettext_lazy('apps.applications.language.MESSAGES.status_employers_only', 'Only employers can change application status.'),
    'status_vacancy_owner_only': pgettext_lazy('apps.applications.language.MESSAGES.status_vacancy_owner_only', 'Only the vacancy owner can change the application status.'),
    'application_submitted': pgettext_lazy('apps.applications.language.MESSAGES.application_submitted', 'Application submitted.'),
    'mail_status_subject': pgettext_lazy('apps.applications.language.MESSAGES.mail_status_subject', 'Your application for "{vacancy}": {status}'),
    'mail_status_body': pgettext_lazy('apps.applications.language.MESSAGES.mail_status_body', 'Hello, {name}!\n\nThe status of your application for "{vacancy}" at {company} has changed to: {status}.\n{comment}\nJumys Tap'),
    'mail_comment': pgettext_lazy('apps.applications.language.MESSAGES.mail_comment', 'Comment: {comment}\n'),
    'mail_new_subject': pgettext_lazy('apps.applications.language.MESSAGES.mail_new_subject', 'New application for "{vacancy}"'),
    'mail_new_body': pgettext_lazy('apps.applications.language.MESSAGES.mail_new_body', 'Hello, {name}!\n\n{applicant} applied for "{vacancy}" with the resume "{resume}".\n\nJumys Tap'),
}
STATUS_LABELS = {
    'applied': pgettext_lazy('apps.applications.language.STATUS_LABELS.applied', 'Applied'),
    'viewed': pgettext_lazy('apps.applications.language.STATUS_LABELS.viewed', 'Viewed'),
    'interview': pgettext_lazy('apps.applications.language.STATUS_LABELS.interview', 'Interview'),
    'accepted': pgettext_lazy('apps.applications.language.STATUS_LABELS.accepted', 'Accepted'),
    'rejected': pgettext_lazy('apps.applications.language.STATUS_LABELS.rejected', 'Rejected'),
}
LEVEL_LABELS = {
    'beginner': pgettext_lazy('apps.applications.language.LEVEL_LABELS.beginner', 'Beginner'),
    'intermediate': pgettext_lazy('apps.applications.language.LEVEL_LABELS.intermediate', 'Intermediate'),
    'advanced': pgettext_lazy('apps.applications.language.LEVEL_LABELS.advanced', 'Advanced'),
    'expert': pgettext_lazy('apps.applications.language.LEVEL_LABELS.expert', 'Expert'),
}


def t(key, language=None, **kwargs):
    return render_text(MESSAGES[key], language, **kwargs)


def status_label(status, language=None):
    text = STATUS_LABELS.get(status)
    return render_text(text, language) if text else status


def level_label(level, language=None):
    text = LEVEL_LABELS.get(level)
    return render_text(text, language) if text else level
