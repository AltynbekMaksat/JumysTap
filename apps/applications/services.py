from django.db import transaction

from .models import Application, ApplicationStatusHistory
from .notifications import notify_status_change

@transaction.atomic
def change_application_status(application, new_status, changed_by, commnent=""):
    application = Application.object.select_for_update().get(pk=application.pk)
    application.status = new_status
    application.save(update_fields=["status", "updated_at"])

    ApplicationStatusHistory.objects.create(
        application=application, 
        status=new_status,
        changed_by=changed_by,
        comment=comment,
    )
    transaction.on_commit(lambda: notify_status_change(application, comment))
    return application