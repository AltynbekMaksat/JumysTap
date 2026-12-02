from django.db import transaction

from .models import Application, ApplicationStatusHistory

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
    return application