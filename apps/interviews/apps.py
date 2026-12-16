from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class InterviewsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.interviews"
    verbose_name = _("Interviews")

    def ready(self):
        from . import signals  # noqa: F401