from typing import Any

from django.utils.translation import pgettext_lazy

from base.i18n import current_language, render_text


MESSAGES = {
    'category_name_short': pgettext_lazy('apps.vacancies.language.MESSAGES.category_name_short', 'Category name must be at least 2 characters long.'),
    'vacancy_title_short': pgettext_lazy('apps.vacancies.language.MESSAGES.vacancy_title_short', 'Vacancy title must be at least 2 characters long.'),
    'vacancy_description_empty': pgettext_lazy('apps.vacancies.language.MESSAGES.vacancy_description_empty', 'Vacancy description cannot be empty.'),
    'salary_min_negative': pgettext_lazy('apps.vacancies.language.MESSAGES.salary_min_negative', 'Minimum salary cannot be negative.'),
    'salary_max_negative': pgettext_lazy('apps.vacancies.language.MESSAGES.salary_max_negative', 'Maximum salary cannot be negative.'),
    'salary_range_invalid': pgettext_lazy('apps.vacancies.language.MESSAGES.salary_range_invalid', 'Maximum salary must be greater than or equal to minimum salary.'),
    'vacancy_employer_only': pgettext_lazy('apps.vacancies.language.MESSAGES.vacancy_employer_only', 'Only employers or administrators can create vacancies.'),
    'vacancy_owner_only': pgettext_lazy('apps.vacancies.language.MESSAGES.vacancy_owner_only', 'Only the company owner or an administrator can modify this vacancy.'),
    'category_admin_only': pgettext_lazy('apps.vacancies.language.MESSAGES.category_admin_only', 'Only administrators can create, update, or delete job categories.'),
}


def translate_message(request: Any, key: str) -> str:
    return render_text(MESSAGES[key])


def get_requested_language(request) -> str:
    # middleware / JWT authentication already chose the language
    return current_language()
