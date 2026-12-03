from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from .cache_utils import invalidate_interview_cache
from .models import Interview, InterviewFeedBack


def _participant_ids(interview):
    """Job seeker and employer of an interview"""
    try:
        application = interview.application
        return {application.user_id, application.vacancy.company.owner_id}
    except ObjectDoesNotExist:
        return set()


def _invalidate_after_commit(user_ids):
    transaction.on_commit(lambda: invalidate_interview_cache(*user_ids))


@receiver([post_save, post_delete], sender=Interview)
def invalidate_on_interview_change(sender, instance, **kwargs):
    _invalidate_after_commit(_participant_ids(instance))


@receiver([post_save, post_delete], sender=InterviewFeedBack)
def invalidate_on_feedback_change(sender, instance, **kwargs):
    try: 
        interview = instance.interview 
    except ObjectDoesNotExist:
        _invalidate_after_commit(set())
        return
    _invalidate_after_commit(_participant_ids(interview))

    