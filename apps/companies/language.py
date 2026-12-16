from typing import Any

from django.utils.translation import pgettext_lazy

from base.i18n import current_language, render_text


MESSAGES = {
    'company_name_short': pgettext_lazy('apps.companies.language.MESSAGES.company_name_short', 'Company name must contain at least 2 characters.'),
    'company_industry_required': pgettext_lazy('apps.companies.language.MESSAGES.company_industry_required', 'Industry cannot be empty.'),
    'review_comment_required': pgettext_lazy('apps.companies.language.MESSAGES.review_comment_required', 'Review comment cannot be empty.'),
    'review_rating_invalid': pgettext_lazy('apps.companies.language.MESSAGES.review_rating_invalid', 'Rating must be between 1 and 5.'),
    'company_employer_only': pgettext_lazy('apps.companies.language.MESSAGES.company_employer_only', 'Only employers or administrators can modify companies.'),
    'company_owner_only': pgettext_lazy('apps.companies.language.MESSAGES.company_owner_only', 'Only the company owner or an administrator can modify this company.'),
    'review_author_only': pgettext_lazy('apps.companies.language.MESSAGES.review_author_only', 'Only the author or an administrator can modify this review.'),
}


def translate_message(request: Any, key: str) -> str:
    return render_text(MESSAGES[key])


def get_requested_language(request) -> str:
    # middleware / JWT authentication already chose the language
    return current_language()
