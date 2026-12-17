from django.utils import translation

from settings.language import DEFAULT_LANGUAGE, normalize_language

MESSAGES = {
    "end_before_start": {
        "en": "End date cannot be earlier than start date.",
        "ru": "Дата окончания не может быть раньше даты начала.",
        "kk": "Аяқталу күні басталу күнінен ерте болмауы керек.",
    },
    "cannot_move_record": {
        "en": "You cannot move this record to another resume.",
        "ru": "Эту запись нельзя перенести в другое резюме.",
        "kk": "Бұл жазбаны басқа түйіндемеге ауыстыруға болмайды.",
    },
    "mail_reminder_subject": {
        "en": "{count} application(s) are waiting for your review",
        "ru": "Заявок, ожидающих рассмотрения: {count}",
        "kk": "Қарауды күтіп тұрған өтінімдер: {count}",
    },
    "mail_reminder_body": {
        "en": (
            "Hello, {name}!\n\nThese applications have been waiting "
            "for more than {hours} h:\n{lines}\n\nJumysTap"
        ),
        "ru": (
            "Здравствуйте, {name}!\n\nЭти заявки ждут рассмотрения "
            "больше чем {hours} ч:\n{lines}\n\nJumysTap"
        ),
        "kk": (
            "Сәлеметсіз бе, {name}!\n\nБұл өтінімдер {hours} сағаттан "
            "астам қарауды күтуде:\n{lines}\n\nJumysTap"
        ),
    },
    "skill_name_empty": {
        "en": "Skill name cannot be empty.",
        "ru": "Название навыка не может быть пустым.",
        "kk": "Дағды атауы бос болмауы керек.",
    },
    "skill_exists": {
        "en": "Skill with this name already exists.",
        "ru": "Навык с таким названием уже существует.",
        "kk": "Мұндай атаумен дағды бұрыннан бар.",
    },
    "skill_already_added": {
        "en": "This skill is already added to the resume.",
        "ru": "Этот навык уже добавлен в резюме.",
        "kk": "Бұл дағды түйіндемеге қосылып қойған.",
    },
    "title_empty": {
        "en": "Title cannot be empty.",
        "ru": "Название не может быть пустым.",
        "kk": "Атауы бос болмауы керек.",
    },
    "too_many_requests": {
        "en": "Too many requests. Try again later",
        "ru": "Слишком много запросов. Попробуйте позже",
        "kk": "Сұраныстар тым көп. Кейінірек қайталаңыз",
    },
    "invalid_resume_id": {
        "en": "Invalid resume id.",
        "ru": "Неверный id резюме.",
        "kk": "Түйіндеме id-і қате.",
    },
    "translation_exists": {
        "en": "This resume already has a translation into this language.",
        "ru": "У резюме уже есть перевод на этот язык.",
        "kk": "Түйіндеменің бұл тілге аудармасы бұрыннан бар.",
    },
    "translation_same_language": {
        "en": "The translation language must differ from the resume language.",
        "ru": "Язык перевода должен отличаться от языка резюме.",
        "kk": "Аударма тілі түйіндеме тілінен өзгеше болуы керек.",
    },
    "resume_seekers_only": {
        "en": "Only job seekers can manage resumes.",
        "ru": "Управлять резюме могут только соискатели.",
        "kk": "Түйіндемені тек жұмыс іздеушілер басқара алады.",
    },
    "resume_own_data_only": {
        "en": "You can manage only your own resume data.",
        "ru": "Можно менять только данные своих резюме.",
        "kk": "Тек өз түйіндемеңіздің деректерін өзгерте аласыз.",
    },
    "apply_seekers_only": {
        "en": "Only job seekers can apply for vacancies.",
        "ru": "Откликаться на вакансии могут только соискатели.",
        "kk": "Бос орындарға тек жұмыс іздеушілер өтінім бере алады.",
    },
    "vacancy_inactive": {
        "en": "This vacancy is no longer active.",
        "ru": "Эта вакансия больше не активна.",
        "kk": "Бұл бос орын енді белсенді емес.",
    },
    "own_resume_only": {
        "en": "You can apply only with your own resume.",
        "ru": "Откликаться можно только со своим резюме.",
        "kk": "Тек өз түйіндемеңізбен өтінім бере аласыз.",
    },
    "already_applied": {
        "en": "You have already applied for this vacancy.",
        "ru": "Вы уже откликнулись на эту вакансию.",
        "kk": "Сіз бұл бос орынға өтінім беріп қойғансыз.",
    },
    "status_same": {
        "en": "Application already has status '{status}'.",
        "ru": "У заявки уже статус «{status}».",
        "kk": "Өтінімнің мәртебесі қазірдің өзінде «{status}».",
    },
    "status_transition": {
        "en": (
            "Cannot change status from '{current}' to '{new}'. "
            "Allowed: {allowed}."
        ),
        "ru": (
            "Нельзя сменить статус с «{current}» на «{new}». "
            "Можно: {allowed}."
        ),
        "kk": (
            "Мәртебені «{current}» күйінен «{new}» күйіне "
            "ауыстыруға болмайды. Рұқсат: {allowed}."
        ),
    },
    "status_none": {
        "en": "none",
        "ru": "нельзя",
        "kk": "жоқ",
    },
    "unknown_status": {
        "en": "Unknown status.",
        "ru": "Неизвестный статус.",
        "kk": "Белгісіз мәртебе.",
    },
    "vacancy_id_number": {
        "en": "Vacancy id must be a number.",
        "ru": "id вакансии должен быть числом.",
        "kk": "Бос орын id-і сан болуы керек.",
    },
    "company_id_number": {
        "en": "Company id must be a number.",
        "ru": "id компании должен быть числом.",
        "kk": "Компания id-і сан болуы керек.",
    },
    "no_access_application": {
        "en": "You do not have access to this application.",
        "ru": "У вас нет доступа к этой заявке.",
        "kk": "Бұл өтінімге қол жеткізуіңіз жоқ.",
    },
    "applicant_only": {
        "en": "Only the applicant can change this application.",
        "ru": "Изменять заявку может только её автор.",
        "kk": "Өтінімді тек оның авторы өзгерте алады.",
    },
    "cannot_withdraw": {
        "en": (
            "You cannot withdraw an application after an interview "
            "or a final decision."
        ),
        "ru": (
            "Нельзя отозвать заявку после интервью "
            "или окончательного решения."
        ),
        "kk": (
            "Сұхбаттан немесе соңғы шешімнен кейін өтінімді "
            "қайтарып алуға болмайды."
        ),
    },
    "edit_before_viewed": {
        "en": "You can edit the application only before it is viewed.",
        "ru": "Изменить заявку можно только до того, как её просмотрели.",
        "kk": "Өтінімді тек ол қаралғанға дейін өзгертуге болады.",
    },
    "status_employers_only": {
        "en": "Only employers can change application status.",
        "ru": "Менять статус заявки могут только работодатели.",
        "kk": "Өтінім мәртебесін тек жұмыс берушілер өзгерте алады.",
    },
    "status_vacancy_owner_only": {
        "en": "Only the vacancy owner can change the application status.",
        "ru": "Менять статус заявки может только владелец вакансии.",
        "kk": "Өтінім мәртебесін тек бос орын иесі өзгерте алады.",
    },
    "application_submitted": {
        "en": "Application submitted.",
        "ru": "Заявка отправлена.",
        "kk": "Өтінім жіберілді.",
    },
    "mail_status_subject": {
        "en": "Your application for \"{vacancy}\": {status}",
        "ru": "Ваша заявка на «{vacancy}»: {status}",
        "kk": "«{vacancy}» бос орнына өтініміңіз: {status}",
    },
    "mail_status_body": {
        "en": (
            "Hello, {name}!\n\nThe status of your application "
            "for \"{vacancy}\" at {company} has changed to: "
            "{status}.\n{comment}\nJumys Tap"
        ),
        "ru": (
            "Здравствуйте, {name}!\n\nСтатус вашей заявки "
            "на «{vacancy}» в компании {company} изменился: "
            "{status}.\n{comment}\nJumys Tap"
        ),
        "kk": (
            "Сәлеметсіз бе, {name}!\n\n{company} компаниясындағы "
            "«{vacancy}» бос орнына өтініміңіздің мәртебесі "
            "өзгерді: {status}.\n{comment}\nJumys Tap"
        ),
    },
    "mail_comment": {
        "en": "Comment: {comment}\n",
        "ru": "Комментарий: {comment}\n",
        "kk": "Пікір: {comment}\n",
    },
    "mail_new_subject": {
        "en": "New application for \"{vacancy}\"",
        "ru": "Новая заявка на «{vacancy}»",
        "kk": "«{vacancy}» бос орнына жаңа өтінім",
    },
    "mail_new_body": {
        "en": (
            "Hello, {name}!\n\n{applicant} applied for \"{vacancy}\" "
            "with the resume \"{resume}\".\n\nJumys Tap"
        ),
        "ru": (
            "Здравствуйте, {name}!\n\nНовый отклик на «{vacancy}» "
            "от {applicant} с резюме «{resume}».\n\nJumys Tap"
        ),
        "kk": (
            "Сәлеметсіз бе, {name}!\n\n{applicant} «{vacancy}» "
            "бос орнына «{resume}» түйіндемесімен өтінім берді."
            "\n\nJumys Tap"
        ),
    },
}

STATUS_LABELS = {
    "applied": {"en": "Applied", "ru": "Отправлена", "kk": "Жіберілді"},
    "viewed": {"en": "Viewed", "ru": "Просмотрена", "kk": "Қаралды"},
    "interview": {"en": "Interview", "ru": "Интервью", "kk": "Сұхбат"},
    "accepted": {"en": "Accepted", "ru": "Принята", "kk": "Қабылданды"},
    "rejected": {"en": "Rejected", "ru": "Отклонена", "kk": "Қабылданбады"},
}

LEVEL_LABELS = {
    "beginner": {"en": "Beginner", "ru": "Начальный", "kk": "Бастапқы"},
    "intermediate": {"en": "Intermediate", "ru": "Средний", "kk": "Орташа"},
    "advanced": {"en": "Advanced", "ru": "Продвинутый", "kk": "Жоғары"},
    "expert": {"en": "Expert", "ru": "Эксперт", "kk": "Сарапшы"},
}


def current_language():
    return normalize_language(translation.get_language()) or DEFAULT_LANGUAGE


def _pick(variants, language=None):
    language = normalize_language(language) or current_language()
    return variants.get(language, variants[DEFAULT_LANGUAGE])


def t(key, language=None, **kwargs):
    text = _pick(MESSAGES[key], language)
    return text.format(**kwargs) if kwargs else text


def status_label(status, language=None):
    variants = STATUS_LABELS.get(status)
    return _pick(variants, language) if variants else status


def level_label(level, language=None):
    variants = LEVEL_LABELS.get(level)
    return _pick(variants, language) if variants else level
