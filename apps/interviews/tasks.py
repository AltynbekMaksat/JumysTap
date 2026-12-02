import logging 
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.db import transaction
from django.utils import timezone 

from apps.companies.tasks import send_once

from .models import Interview
from .services import interview_start_datetime

logger = logging.getLogger(__name__)

REMINDER_WINDOW = timedelta(hours=24)

"""Demand execution on-demand tasks run a few seconds after the request,
so a quick cancel or edit can still stop a notification."""

NOTIFY_DELAY = getattr(settings, "INTERVIEW_NOTIFICATION_DELAY", 10)

RETRY = {
    "autoretry_for": (Exception,),
    "retry_backoff": True,
    "max_retries": 3,
}

def queue_after_commit(task, *args):
    """Queue 'task' with a delay, only after the db transaction is committed."""
    transaction.on_commit(
        lambda: task.apply_async(args=args, countdown=NOTIFY_DELAY)
    )


def _load(interview_id):
    return(
        Interview.objects.select_related("application__user", "application__vacancy__company__owner",)
        .filter(pk=interview_id)
        .first()
    )


def _when(interview):
    return(
        f"{interview.date}"
        f"{interview.start_time:%H:%M}-{interview.end_time:%H:%M}"
    )


def _slot_key(interview):
    return f"{interview.date:%Y%m%d} {interview.start_time:%H%M}"


def _notify_both(interview, event, subject, body):
    """Send to the job seeker and the employer. The key contains the event, 
    the interview, the time slot and the role, so each person gets each message once, and a rescheduled interview notifies again."""
    application = interview.application
    recipients = {
        "job_seeker": application.user.email,
        "employer": application.vacancy.company.owner.email,
    }
    results = []
    for role, email in recipients.items():
        results.append(
            send_once(
                key=f"interview={event}:{interview.pk}:{_slot_key(interview)}:{role}",
                email=email,
                subject=subject,
                message=body,
            )
        )
    return results


#--------------------on demand


@shared_task(**RETRY)
def notify_interview_scheduled(interview_id):
    """Invitation sent when an interview is created."""
    interview = _load(interview_id)
    if interview is None:
        return "not_found"
    if interview.status != Interview.Status.SCHEDULED:
        return "not_scheduled" 

    return _notify_both(
        interview, 
        "scheduled",
        "Interview invitation",
        f"An interview is scheduled for {_when(interview)}.",
    )


@shared_task(**RETRY)
def notify_interview_rescheduled(interview_id, old_date, old_start_time):
    """Schedule change sent when the date ot start time was changed."""
    interview = _load(interview_id)
    if interview is None:
        return "not_found"
    if interview.status != Interview.Status.SCHEDULED:
        return "not_scheduled"

    return _notify_both(
        interview,
        "rescheduled",
        "Interview rescheduled",
        (
            f"The interview was moved from {old_date} {old_start_time}"
            f"to {_when(interview)}."
        ),
    )


@shared_task(**RETRY)
def notify_interview_cancelled(interview_id):
    interview = _load(interview_id)
    if interview is None:
        return "not_found"
    if interview.status != Interview.Status.CANCELLED:
        return "status_changed"

    return _notify_both(
        interview,
        "cancelled",
        "Interview cancelled",
        f"The interivew planned for {_when(interview)} was cancelled.",
    )



#--------------periodic


def _canditates(today):
    return Interview.objects.select_related(
        "application__user",
        "application__vacancy__company__owner",    
    ).filter(
        status=Interview.Status.SCHEDULED,
        reminder_sent_at__isnull=True,
        date__gte=today,
        date__lte=today + timedelta(days=1),
    )


@shared_task
def send_interview_reminder():
    """Periodic  remind both sides about interviews starting with 24h."""
    now = timezone.now()
    today = timezone.localdate()

    sent = 0
    for interview in _canditates(today):
        start = interview_start_datetime(interview.date, interview.start_time)
        if not (now < start <= now + REMINDER_WINDOW):
            continue

        #Cancel check
        interview.refresh_from_db(fields=["status"])
        if interview.status != Interview.Status.SCHEDULED:
            continue

        try:
            _notify_both(
                interview,
                "reminder",
                "Interview reminder",
                f"Reminder your interview starts at {_when(interview)}.",
            )
        except Exception:
            logger.exception("Reminder failed for interview %s", interview.pk)
            continue

        #Duplicate guard
        Interview.objects.filter(
            pk=interview.pk,
            status=Interview.Status.SCHEDULED,
            ).update(reminder_sent_at=now)
        sent +=1

    return sent 