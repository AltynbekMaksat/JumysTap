from django.utils.translation import gettext_noop

from settings.language import (
    get_requested_language,
    normalize_language,
    render_message,
)


MESSAGES = {
    'company_name_short': gettext_noop('Company name must contain at least 2 characters.'),
    'review_comment_required': gettext_noop('Review comment cannot be empty.'),
    'review_rating_invalid': gettext_noop('Rating must be between 1 and 5.'),
    'company_employer_only': gettext_noop('Only employers or administrators can modify companies.'),
    'company_owner_only': gettext_noop('Only the owner or an administrator can modify this company.'),
    'review_author_only': gettext_noop('Only the author or an administrator can modify this review.'),
    'company_industry_required': gettext_noop('Industry cannot be empty.'),
}


def translate_message(request, key: str) -> str:
    return render_message(MESSAGES[key], get_requested_language(request))
