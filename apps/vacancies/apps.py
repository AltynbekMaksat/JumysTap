from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class VacanciesConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.vacancies"
    verbose_name = _("Vacancies")

    def ready(self) -> None:
        from . import signals  # noqa: F401