from django.db import transaction
from django.utils.translation import gettext as _
from rest_framework.exceptions import ValidationError

from .models import Application, ApplicationStatusHistory, STATUS_TRANSITIONS
from .notifications import enqueue_status_change


@transaction.atomic
def change_application_status(
    application, new_status, changed_by, comment=""
):
    application = Application.objects.select_for_update().get(
        pk=application.pk
    )
    if new_status not in STATUS_TRANSITIONS[application.status]:
        raise ValidationError({"status": _("Invalid status transition.")})
    application.status = new_status
    application.save(update_fields=["status", "updated_at"])

    history = ApplicationStatusHistory.objects.create(
        application=application,
        status=new_status,
        changed_by=changed_by,
        comment=comment,
    )
    enqueue_status_change(history)
    return application
