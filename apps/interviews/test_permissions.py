from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.users.models import Role

from .permissions import (
    IsEmployer,
    IsInterviewEmployer,
    IsInterviewJobSeeker,
    IsInterviewParticipant,
)


def make_user(pk, role, is_staff=False, authenticated=True):
    return SimpleNamespace(
        pk=pk, role=role, is_staff=is_staff, is_authenticated=authenticated
    )


def make_request(user, method="GET"):
    return SimpleNamespace(user=user, method=method)


def make_interview(owner_id=1, applicant_id=2):
    return SimpleNamespace(
        application=SimpleNamespace(
            user_id=applicant_id,
            vacancy=SimpleNamespace(company=SimpleNamespace(owner_id=owner_id)),
        )
    )


class PermissionTests(SimpleTestCase):
    def setUp(self):
        self.owner = make_user(1, Role.EMPLOYER)
        self.applicant = make_user(2, Role.JOB_SEEKER)
        self.other_employer = make_user(3, Role.EMPLOYER)
        self.other_seeker = make_user(4, Role.JOB_SEEKER)
        self.staff_seeker = make_user(5, Role.JOB_SEEKER, is_staff=True)
        self.anon = make_user(None, Role.JOB_SEEKER, authenticated=False)
        self.interview = make_interview()
        self.feedback = SimpleNamespace(interview=self.interview)

    def has_perm(self, perm, user, method="GET"):
        return perm.has_permission(make_request(user, method), None)

    def has_obj(self, perm, user, obj=None, method="GET"):
        return perm.has_object_permission(
            make_request(user, method), None, obj or self.interview
        )

    # IsEmployer (interview creation)
    def test_employer_role_required(self):
        self.assertTrue(self.has_perm(IsEmployer(), self.owner))
        self.assertFalse(self.has_perm(IsEmployer(), self.applicant))
        self.assertFalse(self.has_perm(IsEmployer(), self.anon))

    # IsInterviewEmployer (update / delete / complete / feedback)
    def test_only_owning_employer_manages(self):
        p = IsInterviewEmployer()
        self.assertTrue(self.has_obj(p, self.owner, method="PATCH"))
        self.assertFalse(self.has_obj(p, self.other_employer, method="PATCH"))

    def test_job_seeker_cannot_manage(self):
        self.assertFalse(self.has_perm(IsInterviewEmployer(), self.applicant))

    def test_feedback_object_resolves_through_interview(self):
        p = IsInterviewEmployer()
        self.assertTrue(self.has_obj(p, self.owner, self.feedback))
        self.assertFalse(self.has_obj(p, self.other_employer, self.feedback))

    # IsInterviewJobSeeker (confirm)
    def test_only_invited_job_seeker_confirms(self):
        p = IsInterviewJobSeeker()
        self.assertTrue(self.has_obj(p, self.applicant, method="POST"))
        self.assertFalse(self.has_obj(p, self.other_seeker, method="POST"))

    def test_staff_job_seeker_cannot_confirm_others(self):
        self.assertFalse(
            self.has_obj(IsInterviewJobSeeker(), self.staff_seeker, method="POST")
        )

    def test_employer_cannot_confirm(self):
        self.assertFalse(self.has_perm(IsInterviewJobSeeker(), self.owner, "POST"))

    # IsInterviewParticipant (view / cancel)
    def test_participants_can_access(self):
        p = IsInterviewParticipant()
        self.assertTrue(self.has_obj(p, self.owner, method="POST"))
        self.assertTrue(self.has_obj(p, self.applicant, method="POST"))

    def test_strangers_denied(self):
        p = IsInterviewParticipant()
        self.assertFalse(self.has_obj(p, self.other_employer))
        self.assertFalse(self.has_obj(p, self.other_seeker))

    def test_staff_read_only(self):
        p = IsInterviewParticipant()
        self.assertTrue(self.has_obj(p, self.staff_seeker, method="GET"))
        self.assertFalse(self.has_obj(p, self.staff_seeker, method="POST"))

    def test_anonymous_denied(self):
        self.assertFalse(self.has_perm(IsInterviewParticipant(), self.anon))