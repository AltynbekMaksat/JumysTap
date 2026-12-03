
from typing import Any, Optional

from django.core.cache import cache


SUPPORTED_LANGUAGES = {"en", "ru", "kk"}
USER_LANGUAGE_CACHE_TTL = 3600


def normalize_language(value: Optional[str]) -> Optional[str]:
    if not value:
        return None

    language = value.split(",")[0].split("-")[0].strip().lower()
    return language if language in SUPPORTED_LANGUAGES else None


def get_user_preferred_language(user: Any) -> Optional[str]:
    if user is None or not getattr(user, "is_authenticated", False):
        return None

    cache_key = f"vacancies:user-lang:{user.pk}"

    try:
        cached = cache.get(cache_key)
        if cached in SUPPORTED_LANGUAGES:
            return cached
    except Exception:
        pass

    language = normalize_language(
        getattr(user, "preferred_language", None)
    )

    if language:
        try:
            cache.set(cache_key, language, USER_LANGUAGE_CACHE_TTL)
        except Exception:
            pass

    return language


def get_requested_language(request: Any) -> str:
    if request is None:
        return "en"

    query_params = (
        getattr(request, "query_params", None)
        or getattr(request, "GET", {})
    )

    query_lang = normalize_language(query_params.get("lang"))
    if query_lang:
        return query_lang

    header = request.META.get("HTTP_ACCEPT_LANGUAGE")
    header_lang = normalize_language(header)

    if header_lang:
        return header_lang

    user_lang = get_user_preferred_language(
        getattr(request, "user", None)
    )

    if user_lang:
        return user_lang

    middleware_lang = normalize_language(
        getattr(request, "LANGUAGE_CODE", None)
    )

    return middleware_lang or "en"


MESSAGES = {
    "category_name_short": {
        "en": "Category name must be at least 2 characters long.",
        "ru": "Название категории должно содержать минимум 2 символа.",
        "kk": "Санат атауы кемінде 2 таңбадан тұруы керек.",
    },
    "vacancy_title_short": {
        "en": "Vacancy title must be at least 2 characters long.",
        "ru": "Название вакансии должно содержать минимум 2 символа.",
        "kk": "Бос жұмыс орнының атауы кемінде 2 таңбадан тұруы керек.",
    },
    "vacancy_description_empty": {
        "en": "Vacancy description cannot be empty.",
        "ru": "Описание вакансии не может быть пустым.",
        "kk": "Бос жұмыс орнының сипаттамасы бос болмауы керек.",
    },
    "salary_min_negative": {
        "en": "Minimum salary cannot be negative.",
        "ru": "Минимальная зарплата не может быть отрицательной.",
        "kk": "Ең төменгі жалақы теріс болмауы керек.",
    },
    "salary_max_negative": {
        "en": "Maximum salary cannot be negative.",
        "ru": "Максимальная зарплата не может быть отрицательной.",
        "kk": "Ең жоғарғы жалақы теріс болмауы керек.",
    },
    "salary_range_invalid": {
        "en": "Maximum salary must be greater than or equal to minimum salary.",
        "ru": "Максимальная зарплата должна быть больше или равна минимальной.",
        "kk": "Ең жоғарғы жалақы ең төменгі жалақыдан кем болмауы керек.",
    },
    "vacancy_employer_only": {
        "en": "Only employers or administrators can create vacancies.",
        "ru": "Создавать вакансии могут только работодатели или администраторы.",
        "kk": "Бос жұмыс орындарын тек жұмыс берушілер немесе әкімшілер жасай алады.",
    },
    "vacancy_owner_only": {
        "en": "Only the company owner or an administrator can modify this vacancy.",
        "ru": "Изменять вакансию может только владелец компании или администратор.",
        "kk": "Бос жұмыс орнын тек компания иесі немесе әкімші өзгерте алады.",
    },
    "category_admin_only": {
        "en": "Only administrators can create, update, or delete job categories.",
        "ru": "Управлять категориями вакансий могут только администраторы.",
        "kk": "Санаттарды тек әкімшілер жасай, өзгерте немесе жоя алады.",
    },
}


def translate_message(request: Any, key: str) -> str:
    language = get_requested_language(request)
    return MESSAGES[key].get(language, MESSAGES[key]["en"])
