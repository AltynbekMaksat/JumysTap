"""Interview translations (en / ru / kk).

translate(request, key) -> API responses (language taken from the request)
render(language, key)   -> notifications (language taken from the recipient)
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Final

from django.utils.translation import get_language

from apps.companies.language import get_requested_language, normalize_language

if TYPE_CHECKING:
    from django.http import HttpRequest

Language = str
Translations = dict[str, str]

DEFAULT_LANGUAGE: Final[Language] = "en"

MESSAGES: Final[dict[str, Translations]] = {
    # ---- validation errors (serializers) ----
    "must_be_future": {
        "en": "Interview must be in the future.",
        "ru": "Собеседование должно быть назначено на будущее время.",
        "kk": "Сұхбат болашақ уақытқа тағайындалуы керек.",
    },
    "end_after_start": {
        "en": "End time must be after start time.",
        "ru": "Время окончания должно быть позже времени начала.",
        "kk": "Аяқталу уақыты басталу уақытынан кейін болуы керек.",
    },
    "overlap": {
        "en": "This candidate already has an interview at that time.",
        "ru": "У этого кандидата уже назначено собеседование на это время.",
        "kk": "Бұл үміткердің осы уақытта басқа сұхбаты бар.",
    },
    "link_required": {
        "en": "Meeting link is required for online interviews.",
        "ru": "Для онлайн-собеседования необходимо указать ссылку на встречу.",
        "kk": "Онлайн сұхбат үшін кездесу сілтемесі міндетті.",
    },
    "location_required": {
        "en": "Location is required for offline interviews.",
        "ru": "Для очного собеседования необходимо указать место проведения.",
        "kk": "Офлайн сұхбат үшін өтетін орны міндетті.",
    },
    "only_scheduled_editable": {
        "en": "Only scheduled interviews can be changed.",
        "ru": "Изменять можно только запланированные собеседования.",
        "kk": "Тек жоспарланған сұхбатты ғана өзгертуге болады.",
    },
    "schedule_own_only": {
        "en": "You can only schedule interviews for your own vacancies.",
        "ru": "Назначать собеседования можно только по своим вакансиям.",
        "kk": "Сұхбатты тек өз вакансияларыңыз бойынша тағайындауға болады.",
    },
    "vacancy_inactive": {
        "en": "This vacancy is no longer active.",
        "ru": "Эта вакансия больше не активна.",
        "kk": "Бұл вакансия енді белсенді емес.",
    },
    "not_shortlisted": {
        "en": "Only shortlisted candidates can be invited to an interview.",
        "ru": "На собеседование можно приглашать только отобранных кандидатов.",
        "kk": "Сұхбатқа тек іріктелген үміткерлерді шақыруға болады.",
    },
    "feedback_own_only": {
        "en": "You can only record results for your own interviews.",
        "ru": "Записывать результаты можно только для своих собеседований.",
        "kk": "Нәтижені тек өз сұхбаттарыңызға жазуға болады.",
    },
    "feedback_add_own_only": {
        "en": "You can only add feedback to your own interviews.",
        "ru": "Добавлять отзыв можно только к своим собеседованиям.",
        "kk": "Пікірді тек өз сұхбаттарыңызға қосуға болады.",
    },
    "feedback_completed_only": {
        "en": "Feedback can only be added to completed interviews.",
        "ru": "Отзыв можно добавить только к завершённым собеседованиям.",
        "kk": "Пікірді тек аяқталған сұхбатқа қосуға болады.",
    },
    "feedback_exists": {
        "en": "Feedback already exists for this interview.",
        "ru": "Для этого собеседования отзыв уже существует.",
        "kk": "Бұл сұхбатқа пікір бұрыннан бар.",
    },
    # ---- status messages (views) ----
    "not_scheduled": {
        "en": "Interview is not in scheduled status.",
        "ru": "Собеседование не находится в статусе «запланировано».",
        "kk": "Сұхбат «жоспарланған» күйінде емес.",
    },
    "not_started": {
        "en": "Interview has not started yet.",
        "ru": "Собеседование ещё не началось.",
        "kk": "Сұхбат әлі басталған жоқ.",
    },
    "cannot_delete_completed": {
        "en": "Completed interviews cannot be deleted.",
        "ru": "Завершённые собеседования нельзя удалять.",
        "kk": "Аяқталған сұхбатты жоюға болмайды.",
    },
    # ---- permission messages ----
    "perm_employer_only": {
        "en": "Only employers are able to access this resource.",
        "ru": "Этот ресурс доступен только работодателям.",
        "kk": "Бұл ресурс тек жұмыс берушілерге қолжетімді.",
    },
    "perm_owner_only": {
        "en": "Only the employer who owns this vacancy can do this.",
        "ru": "Это действие доступно только работодателю, которому принадлежит вакансия.",
        "kk": "Бұл әрекетті тек вакансияның иесі жұмыс беруші орындай алады.",
    },
    "perm_seeker_only": {
        "en": "Only the invited job seeker can do this.",
        "ru": "Это действие доступно только приглашённому соискателю.",
        "kk": "Бұл әрекетті тек шақырылған жұмыс іздеуші орындай алады.",
    },
    "perm_not_participant": {
        "en": "You are not a participant of this interview.",
        "ru": "Вы не являетесь участником этого собеседования.",
        "kk": "Сіз бұл сұхбаттың қатысушысы емессіз.",
    },
    # ---- labels shown in API responses ----
    "status_scheduled": {"en": "Scheduled", "ru": "Запланировано", "kk": "Жоспарланған"},
    "status_completed": {"en": "Completed", "ru": "Завершено", "kk": "Аяқталған"},
    "status_cancelled": {"en": "Cancelled", "ru": "Отменено", "kk": "Жойылған"},
    "type_online": {"en": "Online", "ru": "Онлайн", "kk": "Онлайн"},
    "type_offline": {"en": "Offline", "ru": "Офлайн", "kk": "Офлайн"},
    "type_phone": {"en": "Phone", "ru": "По телефону", "kk": "Телефон арқылы"},
    # ---- notifications (email subject + body) ----
    "notify_scheduled_subject": {
        "en": "Interview invitation",
        "ru": "Приглашение на собеседование",
        "kk": "Сұхбатқа шақыру",
    },
    "notify_scheduled_body": {
        "en": "An interview is scheduled for {when}.",
        "ru": "Собеседование назначено на {when}.",
        "kk": "Сұхбат {when} уақытына тағайындалды.",
    },
    "notify_rescheduled_subject": {
        "en": "Interview rescheduled",
        "ru": "Собеседование перенесено",
        "kk": "Сұхбат уақыты ауыстырылды",
    },
    "notify_rescheduled_body": {
        "en": "The interview was moved from {old} to {when}.",
        "ru": "Собеседование перенесено с {old} на {when}.",
        "kk": "Сұхбат {old} уақытынан {when} уақытына ауыстырылды.",
    },
    "notify_cancelled_subject": {
        "en": "Interview cancelled",
        "ru": "Собеседование отменено",
        "kk": "Сұхбат жойылды",
    },
    "notify_cancelled_body": {
        "en": "The interview planned for {when} was cancelled.",
        "ru": "Собеседование, запланированное на {when}, отменено.",
        "kk": "{when} уақытына жоспарланған сұхбат жойылды.",
    },
    "notify_reminder_subject": {
        "en": "Interview reminder",
        "ru": "Напоминание о собеседовании",
        "kk": "Сұхбат туралы еске салу",
    },
    "notify_reminder_body": {
        "en": "Reminder: your interview starts at {when}.",
        "ru": "Напоминание: собеседование состоится {when}.",
        "kk": "Еске салу: сұхбат {when} уақытында өтеді.",
    },
}


def render(language: Language | None, key: str, **params: Any) -> str:
    """Text for an explicit language; falls back to English."""
    texts = MESSAGES[key]
    text = texts.get(language or "") or texts[DEFAULT_LANGUAGE]
    return text.format(**params) if params else text


def translate(request: HttpRequest | None, key: str, **params: Any) -> str:
    """Text in the language of the current request (header, user, middleware)."""
    if request is not None and not hasattr(request, "META"):
        request = None  # bare request objects used in unit tests
    return render(get_requested_language(request), key, **params)


def translate_active(key: str, **params: Any) -> str:
    """Text in Django's active language (admin, forms, full_clean(): no request)."""
    return render(normalize_language(get_language()), key, **params)


def user_language(user: Any) -> Language:
    """Preferred language of a user, for notifications sent without a request."""
    return normalize_language(getattr(user, "preferred_language", None)) or DEFAULT_LANGUAGE