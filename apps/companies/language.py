from typing import Any, Optional

SUPPORTED_LANGUAGES = {"en", "ru", "kk"}


def normalize_language(value: Optional[str]) -> Optional[str]:
    if not value:
        return None

    language = value.split(",")[0].split("-")[0].strip().lower()

    return language if language in SUPPORTED_LANGUAGES else None


def get_requested_language(request: Any) -> str:
    if request is None:
        return "en"

    header = request.META.get("HTTP_ACCEPT_LANGUAGE")
    language = normalize_language(header)

    if language:
        return language

    user = getattr(request, "user", None)

    if user is not None and user.is_authenticated:
        language = normalize_language(
            getattr(user, "preferred_language", None)
        )

        if language:
            return language

    language = normalize_language(
        getattr(request, "LANGUAGE_CODE", None)
    )

    return language or "en"

MESSAGES = {
    "company_name_short": {
        "en": "Company name must contain at least 2 characters.",
        "ru": "Название компании должно содержать минимум 2 символа.",
        "kk": "Компания атауы кемінде ә таңбадан тұруы керек.",
    },
    "company_inducrty_required": {
        "en": "Industry cannot be empty.",
        "ru": "Отрасль компании не может быть пустой.",
        "kk": "Компания саласы бос болмауы керек.",
    },
    "review_comment_required": {
        "en": "Review comment cannot be empty.",
        "ru": "Комментарий отзыва не может быть пустым.",
        "kk": "Пікір мәтіні бос болмауы керек.",
    },
    "review_rating_invalid": {
        "en": "Rating must be between 1 and 5.",
        "ru": "Оценка должна быть от 1 до 5.",
        "kk": "Баға 1 мен 5 аралығында болуы керек.",
    },
    "company_employer_only": {
        "en": "Rating must be between 1 and 5.",
        "ru": "Изменять компании могут только работадатели или администраторы.",
        "kk": "Компанияларды тек жұмыс берушілер немене әкімшелер өзгерте алады.",
    },
    "company_owner_only": {
        "en": "Rating must be between 1 and 5.",
        "ru": "Изменять компанию может только владелец или администатор.",
        "kk": "Компанияны тек иесі немесе әкімші өзгерте алады.",
    },
    "review_author_only": {
        "en": "Rating must be between 1 and 5.",
        "ru": "Изменять отзыв может только автор или администратор.",
        "kk": "Пікірді тек авторы немесе әкімші өзгерте алады.",
    },
}


def translate_message(request: Any, key: str) -> str:
    language = get_requested_language(request)
    return MESSAGES[key].get(language, MESSAGES[key]["en"])
