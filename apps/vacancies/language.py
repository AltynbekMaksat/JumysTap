from django.utils.translation import gettext_noop

from settings.language import (
    get_requested_language,
    get_user_preferred_language,
    normalize_language,
    render_message,
)


MESSAGES = {
    'category_name_short': gettext_noop('Category name must be at least 2 characters long.'),
    'vacancy_title_short': gettext_noop('Vacancy title must be at least 2 characters long.'),
    'vacancy_description_empty': gettext_noop('Vacancy description cannot be empty.'),
    'salary_min_negative': gettext_noop('Minimum salary cannot be negative.'),
    'salary_max_negative': gettext_noop('Maximum salary cannot be negative.'),
    'salary_range_invalid': gettext_noop('Maximum salary must be greater than or equal to minimum salary.'),
    'vacancy_employer_only': gettext_noop('Only employers or administrators can create vacancies.'),
    'vacancy_owner_only': gettext_noop('Only the company owner or an administrator can modify this vacancy.'),
    'category_admin_only': gettext_noop('Only administrators can create, update, or delete job categories.'),
}


def translate_message(request, key: str) -> str:
    return render_message(MESSAGES[key], get_requested_language(request))
