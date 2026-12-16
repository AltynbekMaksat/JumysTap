
"""
Django settings for settings project.
"""

from pathlib import Path
from datetime import timedelta

from celery.schedules import crontab
from decouple import config

from .conf import SECRET_KEY, REDIS_URL, CELERY_BROKER_URL, CELERY_RESULT_BACKEND


BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = False

ALLOWED_HOSTS = []


# Application definition

INSTALLED_APPS = [
    "unfold",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "apps.users.apps.UsersConfig",
    "apps.companies.apps.CompaniesConfig",
    "apps.vacancies.apps.VacanciesConfig",
    "apps.applications.apps.ApplicationsConfig",
    "apps.interviews.apps.InterviewsConfig",
]


MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.users.middleware.UserLanguageMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "settings.urls"


TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


WSGI_APPLICATION = "settings.wsgi.application"


# Database

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME"),
        "USER": config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    }
}


# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# Internationalization

LANGUAGE_CODE = "en"

LANGUAGES = [
    ("en", "English"),
    ("ru", "Russian"),
    ("kk", "Kazakh"),
]

LOCALE_PATHS = [
    BASE_DIR / "locale",
]

TIME_ZONE = "Asia/Almaty"

USE_I18N = True

USE_TZ = True


# Static files

STATIC_URL = "static/"


# Default primary key field type

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Custom user model

AUTH_USER_MODEL = "users.User"


# Django REST Framework

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.users.authentication.UserLanguageJWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PAGINATION_CLASS": "base.pagination.CustomPageNumberPagination",
    "PAGE_SIZE": 10,
}


# Celery configuration

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "AUTH_HEADER_TYPES": ("Bearer",),
}

CELERY_TASK_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_RESULT_SERIALIZER = "json"

CELERY_TIMEZONE = TIME_ZONE

CELERY_BEAT_SCHEDULE = {
    "remind-pending-company-verifications": {
        "task": (
            "apps.companies.tasks."
            "remind_admins_pending_verifications"
        ),
        "schedule": 3600.0,
    },
    "remind-users-incomplete-profiles": {
        "task": "apps.users.tasks.remind_incomplete_profiles",
        "schedule": crontab(
            day_of_week="monday",
            hour=9,
            minute=0,
        ),
    },
    "deactivate-expired-vacancies": {
        "task": "apps.vacancies.tasks.deactivate_expired_vacancies",
        "schedule": 3600.0,
    },
    "remind-employers-pending-applications": {
        "task": (
            "apps.applications.tasks."
            "remind_employers_pending_applications"
        ),
        "schedule": crontab(hour=9, minute=0),
    },
    "send-interview-reminders": {
        "task": "apps.interviews.tasks.send_interview_reminder",
        "schedule": 900.0,
    },
}


# Email configuration

DEFAULT_FROM_EMAIL = "noreply@jumystap.local"
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"


# Redis cache configuration

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
        "TIMEOUT": 300,
        "KEY_PREFIX": "jumystap",
    }
}


# Company cache configuration

COMPANY_CACHE_TIMEOUT = 300
COMPANY_REVIEW_CACHE_TIMEOUT = 120


# Application cache and rate limit configuration

APPLICATION_CACHE_TIMEOUT = 300
APPLICATION_REVIEW_REMINDER_HOURS = 24

APPLICATION_RATE_LIMITS = {
    "create": (10, 3600),
    "update": (30, 3600),
    "status": (60, 3600),
    "read": (300, 3600),
}


# Interview cache configuration

INTERVIEW_CACHE_TIMEOUT = 120
INTERVIEW_LIST_CACHE_TIMEOUT = 60
