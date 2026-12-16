from django.utils.translation import gettext_noop

from settings.language import current_language, render_message


MESSAGES = {
    'end_before_start': gettext_noop('End date cannot be earlier than start date.'),
    'cannot_move_record': gettext_noop('You cannot move this record to another resume.'),
    'mail_reminder_subject': gettext_noop('{count} application(s) are waiting for your review'),
    'mail_reminder_body': gettext_noop('Hello, {name}!\n\nThese applications have been waiting for more than {hours} h:\n{lines}\n\nJumysTap'),
    'skill_name_empty': gettext_noop('Skill name cannot be empty.'),
    'skill_exists': gettext_noop('Skill with this name already exists.'),
    'skill_already_added': gettext_noop('This skill is already added to the resume.'),
    'title_empty': gettext_noop('Title cannot be empty.'),
    'too_many_requests': gettext_noop('Too many requests. Try again later'),
    'invalid_resume_id': gettext_noop('Invalid resume id.'),
    'translation_exists': gettext_noop('This resume already has a translation into this language.'),
    'translation_same_language': gettext_noop('The translation language must differ from the resume language.'),
    'resume_seekers_only': gettext_noop('Only job seekers can manage resumes.'),
    'resume_own_data_only': gettext_noop('You can manage only your own resume data.'),
    'apply_seekers_only': gettext_noop('Only job seekers can apply for vacancies.'),
    'vacancy_inactive': gettext_noop('This vacancy is no longer active.'),
    'own_resume_only': gettext_noop('You can apply only with your own resume.'),
    'already_applied': gettext_noop('You have already applied for this vacancy.'),
    'status_same': gettext_noop("Application already has status '{status}'."),
    'status_transition': gettext_noop("Cannot change status from '{current}' to '{new}'. Allowed: {allowed}."),
    'status_none': gettext_noop('none'),
    'unknown_status': gettext_noop('Unknown status.'),
    'vacancy_id_number': gettext_noop('Vacancy id must be a number.'),
    'company_id_number': gettext_noop('Company id must be a number.'),
    'no_access_application': gettext_noop('You do not have access to this application.'),
    'applicant_only': gettext_noop('Only the applicant can change this application.'),
    'cannot_withdraw': gettext_noop('You cannot withdraw an application after an interview or a final decision.'),
    'edit_before_viewed': gettext_noop('You can edit the application only before it is viewed.'),
    'status_employers_only': gettext_noop('Only employers can change application status.'),
    'status_vacancy_owner_only': gettext_noop('Only the vacancy owner can change the application status.'),
    'application_submitted': gettext_noop('Application submitted.'),
    'mail_status_subject': gettext_noop('Your application for "{vacancy}": {status}'),
    'mail_status_body': gettext_noop('Hello, {name}!\n\nThe status of your application for "{vacancy}" at {company} has changed to: {status}.\n{comment}\nJumys Tap'),
    'mail_comment': gettext_noop('Comment: {comment}\n'),
    'mail_new_subject': gettext_noop('New application for "{vacancy}"'),
    'mail_new_body': gettext_noop('Hello, {name}!\n\n{applicant} applied for "{vacancy}" with the resume "{resume}".\n\nJumys Tap'),
}


STATUS_LABELS = {
    'applied': gettext_noop('Applied'),
    'viewed': gettext_noop('Viewed'),
    'interview': gettext_noop('Interview'),
    'accepted': gettext_noop('Accepted'),
    'rejected': gettext_noop('Rejected'),
}


LEVEL_LABELS = {
    'beginner': gettext_noop('Beginner'),
    'intermediate': gettext_noop('Intermediate'),
    'advanced': gettext_noop('Advanced'),
    'expert': gettext_noop('Expert'),
}


def t(key: str, language: str | None = None, **kwargs) -> str:
    return render_message(MESSAGES[key], language, **kwargs)


def status_label(status: str, language: str | None = None) -> str:
    return render_message(STATUS_LABELS.get(status, status), language)


def level_label(level: str, language: str | None = None) -> str:
    return render_message(LEVEL_LABELS.get(level, level), language)
