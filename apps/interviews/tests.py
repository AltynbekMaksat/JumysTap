from datetime import time, timedelta

from django.core.exceptions import ValidationError
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.applications.models import (
    Application,
    ApplicationStatus,
    ApplicationStatusHistory,
    Resume,
)
from apps.companies.models import Company
from apps.users.models import Role, User
from apps.vacancies.models import JobCategory, Vacancy

from .models import Interview, InterviewFeedBack


def make_user(name, role):
    return User.objects.create_user(
        username=name, email=f"{name}@test.com", password="pass12345", role=role
    )


def items(response):
    """List endpoints may or may not be paginated."""
    data = response.data
    return data["results"] if isinstance(data, dict) and "results" in data else data


class InterviewTestBase(APITestCase):
    def setUp(self):
        self.employer = make_user("boss", Role.EMPLOYER)
        self.rival = make_user("rival", Role.EMPLOYER)
        self.seeker = make_user("anna", Role.JOB_SEEKER)

        self.company = Company.objects.create(
            owner=self.employer, name="Acme", description="d",
            location="Almaty", industry="IT",
        )
        self.category = JobCategory.objects.create(name="IT")
        self.vacancy = Vacancy.objects.create(
            company=self.company, category=self.category,
            title="Python developer", description="d",
        )
        self.resume = Resume.objects.create(user=self.seeker, title="CV")
        self.application = Application.objects.create(
            user=self.seeker, vacancy=self.vacancy, resume=self.resume,
            status=ApplicationStatus.VIEWED,
        )

    def day(self, offset=1):
        return timezone.localdate() + timedelta(days=offset)

    def payload(self, **overrides):
        data = {
            "application": str(self.application.id),
            "date": self.day().isoformat(),
            "start_time": "10:00",
            "end_time": "11:00",
            "type": "online",
            "meeting_link": "https://meet.example.com/abc",
        }
        data.update(overrides)
        return data

    def make_interview(self, offset=1, **fields):
        defaults = dict(
            application=self.application, date=self.day(offset),
            start_time=time(10, 0), end_time=time(11, 0),
            type=Interview.Type.ONLINE, meeting_link="https://meet.example.com/abc",
        )
        defaults.update(fields)
        return Interview.objects.create(**defaults)

    def make_feedback(self, interview, **fields):
        defaults = dict(
            interview=interview, rating=4, notes="Good",
            recommendation=InterviewFeedBack.Recommendation.HIRE,
            created_by=self.employer,
        )
        defaults.update(fields)
        return InterviewFeedBack.objects.create(**defaults)

    def detail(self, interview):
        return reverse("interview-detail", kwargs={"pk": interview.pk})

    def action_url(self, name, interview):
        return reverse(f"interview-{name}", kwargs={"pk": interview.pk})


class InterviewModelTests(InterviewTestBase):
    def test_database_rejects_end_before_start(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.make_interview(start_time=time(11, 0), end_time=time(10, 0))

    def test_clean_requires_link_for_online_and_location_for_offline(self):
        online = Interview(
            application=self.application, date=self.day(), start_time=time(10),
            end_time=time(11), type=Interview.Type.ONLINE,
        )
        with self.assertRaises(ValidationError):
            online.full_clean()
        offline = Interview(
            application=self.application, date=self.day(), start_time=time(10),
            end_time=time(11), type=Interview.Type.OFFLINE,
        )
        with self.assertRaises(ValidationError):
            offline.full_clean()


class InterviewCreateTests(InterviewTestBase):
    url = "interview-list"

    def post(self, user=None, **overrides):
        self.client.force_authenticate(user or self.employer)
        return self.client.post(
            reverse(self.url), self.payload(**overrides), format="json"
        )

    def test_employer_schedules_interview(self):
        response = self.post()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "scheduled")
        self.application.refresh_from_db()
        self.assertEqual(self.application.status, ApplicationStatus.INTERVIEW)
        self.assertTrue(
            ApplicationStatusHistory.objects.filter(
                application=self.application, status=ApplicationStatus.INTERVIEW
            ).exists()
        )

    def test_job_seeker_cannot_schedule(self):
        self.assertEqual(
            self.post(user=self.seeker).status_code, status.HTTP_403_FORBIDDEN
        )

    def test_other_employer_cannot_schedule(self):
        self.assertEqual(
            self.post(user=self.rival).status_code, status.HTTP_400_BAD_REQUEST
        )

    def test_past_date_rejected(self):
        response = self.post(date=self.day(-1).isoformat())
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("date", response.data)

    def test_end_before_start_rejected(self):
        response = self.post(start_time="12:00", end_time="11:00")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("end_time", response.data)

    def test_online_requires_meeting_link(self):
        response = self.post(meeting_link="")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("meeting_link", response.data)

    def test_offline_requires_location(self):
        response = self.post(type="offline", meeting_link="")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("location", response.data)

    def test_offline_with_location_ok(self):
        response = self.post(type="offline", meeting_link="", location="Abay 1, Almaty")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_phone_needs_neither(self):
        response = self.post(type="phone", meeting_link="")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_not_shortlisted_rejected(self):
        for bad in (
            ApplicationStatus.APPLIED,
            ApplicationStatus.REJECTED,
            ApplicationStatus.ACCEPTED,
        ):
            self.application.status = bad
            self.application.save()
            response = self.post()
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, bad)
            self.assertIn("application", response.data)

    def test_inactive_vacancy_rejected(self):
        self.vacancy.is_active = False
        self.vacancy.save()
        self.assertEqual(self.post().status_code, status.HTTP_400_BAD_REQUEST)

    def test_overlapping_interview_rejected(self):
        self.assertEqual(self.post().status_code, status.HTTP_201_CREATED)
        response = self.post(start_time="10:30", end_time="11:30")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_back_to_back_interviews_allowed(self):
        self.assertEqual(self.post().status_code, status.HTTP_201_CREATED)
        response = self.post(start_time="11:00", end_time="12:00")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)


class InterviewReadTests(InterviewTestBase):
    def test_each_role_sees_only_own_interviews(self):
        self.make_interview()
        for user, expected in ((self.employer, 1), (self.seeker, 1), (self.rival, 0)):
            self.client.force_authenticate(user)
            response = self.client.get(reverse("interview-list"))
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            self.assertEqual(len(items(response)), expected, user.username)

    def test_other_employer_gets_404(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.rival)
        self.assertEqual(
            self.client.get(self.detail(interview)).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_anonymous_is_rejected(self):
        response = self.client.get(reverse("interview-list"))
        self.assertIn(
            response.status_code,
            (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN),
        )

    def test_feedback_hidden_from_job_seeker_but_visible_to_employer(self):
        interview = self.make_interview(offset=-1, status=Interview.Status.COMPLETED)
        self.make_feedback(interview)
        self.client.force_authenticate(self.seeker)
        self.assertNotIn("feedback", self.client.get(self.detail(interview)).data)
        self.client.force_authenticate(self.employer)
        self.assertEqual(
            self.client.get(self.detail(interview)).data["feedback"]["rating"], 4
        )


class InterviewUpdateDeleteTests(InterviewTestBase):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(self.employer)

    def test_patch_changes_location(self):
        interview = self.make_interview(
            type=Interview.Type.OFFLINE, meeting_link="", location="Old"
        )
        response = self.client.patch(
            self.detail(interview), {"location": "New"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["location"], "New")

    def test_rescheduling_resets_confirmation(self):
        interview = self.make_interview(confirmed_at=timezone.now())
        response = self.client.patch(
            self.detail(interview),
            {"start_time": "14:00", "end_time": "15:00"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        interview.refresh_from_db()
        self.assertIsNone(interview.confirmed_at)

    def test_patch_time_unchanged_keeps_confirmation(self):
        interview = self.make_interview(confirmed_at=timezone.now())
        self.client.patch(
            self.detail(interview),
            {"meeting_link": "https://x.example.com"},
            format="json",
        )
        interview.refresh_from_db()
        self.assertIsNotNone(interview.confirmed_at)

    def test_updating_other_fields_of_started_interview_is_allowed(self):
        interview = self.make_interview(
            offset=-1, type=Interview.Type.OFFLINE, meeting_link="", location="A"
        )
        response = self.client.patch(
            self.detail(interview), {"location": "B"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_moving_to_past_rejected(self):
        interview = self.make_interview()
        response = self.client.patch(
            self.detail(interview),
            {"date": self.day(-2).isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_put_replaces_interview_and_ignores_application(self):
        interview = self.make_interview()
        body = self.payload(start_time="15:00", end_time="16:00")
        response = self.client.put(self.detail(interview), body, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["start_time"], "15:00:00")

    def test_completed_and_cancelled_cannot_be_changed(self):
        for state in (Interview.Status.COMPLETED, Interview.Status.CANCELLED):
            interview = self.make_interview(status=state)
            response = self.client.patch(
                self.detail(interview), {"location": "X"}, format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, state)

    def test_other_employer_cannot_update(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.rival)
        response = self.client.patch(
            self.detail(interview), {"location": "X"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_job_seeker_cannot_update_or_delete(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.seeker)
        self.assertEqual(
            self.client.patch(self.detail(interview), {}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(self.detail(interview)).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_delete_scheduled_and_cancelled(self):
        for state in (Interview.Status.SCHEDULED, Interview.Status.CANCELLED):
            interview = self.make_interview(status=state)
            self.assertEqual(
                self.client.delete(self.detail(interview)).status_code,
                status.HTTP_204_NO_CONTENT,
                state,
            )
            self.assertFalse(Interview.objects.filter(pk=interview.pk).exists())

    def test_completed_cannot_be_deleted(self):
        interview = self.make_interview(offset=-1, status=Interview.Status.COMPLETED)
        self.assertEqual(
            self.client.delete(self.detail(interview)).status_code,
            status.HTTP_400_BAD_REQUEST,
        )
        self.assertTrue(Interview.objects.filter(pk=interview.pk).exists())


class InterviewActionTests(InterviewTestBase):
    def test_job_seeker_confirms(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.seeker)
        response = self.client.post(self.action_url("confirm", interview))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(response.data["confirmed_at"])

    def test_employer_cannot_confirm(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.employer)
        self.assertEqual(
            self.client.post(self.action_url("confirm", interview)).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_cancel_then_cancel_again(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.employer)
        first = self.client.post(self.action_url("cancel", interview))
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data["status"], "cancelled")
        self.assertEqual(
            self.client.post(self.action_url("cancel", interview)).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_cannot_confirm_cancelled_interview(self):
        interview = self.make_interview(status=Interview.Status.CANCELLED)
        self.client.force_authenticate(self.seeker)
        self.assertEqual(
            self.client.post(self.action_url("confirm", interview)).status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_complete_records_feedback(self):
        interview = self.make_interview(offset=-1)
        self.client.force_authenticate(self.employer)
        body = {"rating": 5, "notes": "Excellent", "recommendation": "hire"}
        response = self.client.post(
            self.action_url("complete", interview), body, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "completed")
        self.assertEqual(response.data["feedback"]["recommendation"], "hire")
        self.assertEqual(interview.feedback.created_by, self.employer)

    def test_complete_with_bad_rating_changes_nothing(self):
        interview = self.make_interview(offset=-1)
        self.client.force_authenticate(self.employer)
        body = {"rating": 7, "recommendation": "hire"}
        response = self.client.post(
            self.action_url("complete", interview), body, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        interview.refresh_from_db()
        self.assertEqual(interview.status, Interview.Status.SCHEDULED)
        self.assertFalse(InterviewFeedBack.objects.exists())

    def test_cannot_complete_before_it_starts(self):
        interview = self.make_interview(offset=1)
        self.client.force_authenticate(self.employer)
        body = {"rating": 3, "recommendation": "maybe"}
        response = self.client.post(
            self.action_url("complete", interview), body, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_complete_twice(self):
        interview = self.make_interview(offset=-1)
        self.client.force_authenticate(self.employer)
        body = {"rating": 3, "recommendation": "maybe"}
        self.client.post(self.action_url("complete", interview), body, format="json")
        again = self.client.post(
            self.action_url("complete", interview), body, format="json"
        )
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

    def test_job_seeker_cannot_complete(self):
        interview = self.make_interview(offset=-1)
        self.client.force_authenticate(self.seeker)
        body = {"rating": 3, "recommendation": "maybe"}
        self.assertEqual(
            self.client.post(
                self.action_url("complete", interview), body, format="json"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )


class InterviewFeedbackCrudTests(InterviewTestBase):
    def setUp(self):
        super().setUp()
        self.completed = self.make_interview(
            offset=-1, status=Interview.Status.COMPLETED
        )
        self.list_url = reverse("interview-feedback-list")
        self.client.force_authenticate(self.employer)

    def feedback_url(self, feedback):
        return reverse("interview-feedback-detail", kwargs={"pk": feedback.pk})

    def body(self, **overrides):
        data = {
            "interview": str(self.completed.id),
            "rating": 4,
            "notes": "Solid",
            "recommendation": "hire",
        }
        data.update(overrides)
        return data

    def test_create(self):
        response = self.client.post(self.list_url, self.body(), format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(InterviewFeedBack.objects.get().created_by, self.employer)

    def test_create_requires_completed_interview(self):
        scheduled = self.make_interview(offset=2)
        response = self.client.post(
            self.list_url, self.body(interview=str(scheduled.id)), format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_duplicate_rejected(self):
        self.make_feedback(self.completed)
        response = self.client.post(self.list_url, self.body(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_for_other_employers_interview_rejected(self):
        self.client.force_authenticate(self.rival)
        response = self.client.post(self.list_url, self.body(), format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_rating_must_be_1_to_5(self):
        for bad in (0, 6):
            response = self.client.post(
                self.list_url, self.body(rating=bad), format="json"
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, bad)

    def test_list_and_retrieve_only_own(self):
        feedback = self.make_feedback(self.completed)
        self.assertEqual(len(items(self.client.get(self.list_url))), 1)
        self.assertEqual(
            self.client.get(self.feedback_url(feedback)).status_code,
            status.HTTP_200_OK,
        )
        self.client.force_authenticate(self.rival)
        self.assertEqual(len(items(self.client.get(self.list_url))), 0)
        self.assertEqual(
            self.client.get(self.feedback_url(feedback)).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_job_seeker_has_no_access(self):
        feedback = self.make_feedback(self.completed)
        self.client.force_authenticate(self.seeker)
        self.assertEqual(
            self.client.get(self.list_url).status_code, status.HTTP_403_FORBIDDEN
        )
        self.assertEqual(
            self.client.get(self.feedback_url(feedback)).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_patch_and_put(self):
        feedback = self.make_feedback(self.completed)
        patched = self.client.patch(
            self.feedback_url(feedback), {"rating": 2}, format="json"
        )
        self.assertEqual(patched.status_code, status.HTTP_200_OK)
        self.assertEqual(patched.data["rating"], 2)
        put = self.client.put(
            self.feedback_url(feedback),
            {"rating": 3, "notes": "Changed", "recommendation": "no_hire"},
            format="json",
        )
        self.assertEqual(put.status_code, status.HTTP_200_OK)
        self.assertEqual(put.data["recommendation"], "no_hire")

    def test_interview_cannot_be_changed_on_update(self):
        feedback = self.make_feedback(self.completed)
        other = self.make_interview(
            offset=-2, start_time=time(14), end_time=time(15),
            status=Interview.Status.COMPLETED,
        )
        self.client.patch(
            self.feedback_url(feedback), {"interview": str(other.id)}, format="json"
        )
        feedback.refresh_from_db()
        self.assertEqual(feedback.interview_id, self.completed.id)

    def test_delete_keeps_interview(self):
        feedback = self.make_feedback(self.completed)
        self.assertEqual(
            self.client.delete(self.feedback_url(feedback)).status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(InterviewFeedBack.objects.exists())
        self.assertTrue(Interview.objects.filter(pk=self.completed.pk).exists())


class InterviewPaginationTest(InterviewTestBase):
    def setUp(self):
        super().setUp()
        cache.clear()

    def test_interview_list_pagination(self):
        # Create 12 temporary interviews.
        for offset in range(1, 13):
            self.make_interview(offset=offset)

        self.client.force_authenticate(self.employer)

        # First page: 5 interviews.
        first_response = self.client.get(
            reverse("interview-list"),
            {"page": 1, "page_size": 5},
        )

        self.assertEqual(first_response.status_code, status.HTTP_200_OK)
        self.assertEqual(first_response.data["count"], 12)
        self.assertEqual(first_response.data["total_pages"], 3)
        self.assertEqual(first_response.data["current_page"], 1)
        self.assertEqual(first_response.data["page_size"], 5)
        self.assertEqual(len(first_response.data["results"]), 5)
        self.assertIsNotNone(first_response.data["next"])
        self.assertIsNone(first_response.data["previous"])

        # Second page: another 5 interviews.
        second_response = self.client.get(
            reverse("interview-list"),
            {"page": 2, "page_size": 5},
        )

        self.assertEqual(second_response.status_code, status.HTTP_200_OK)
        self.assertEqual(second_response.data["current_page"], 2)
        self.assertEqual(len(second_response.data["results"]), 5)
        self.assertIsNotNone(second_response.data["next"])
        self.assertIsNotNone(second_response.data["previous"])

        # The first and second pages must contain different interviews.
        first_ids = {
            item["id"] for item in first_response.data["results"]
        }
        second_ids = {
            item["id"] for item in second_response.data["results"]
        }

        self.assertTrue(first_ids.isdisjoint(second_ids))

        # Third page: the remaining 2 interviews.
        third_response = self.client.get(
            reverse("interview-list"),
            {"page": 3, "page_size": 5},
        )

        self.assertEqual(third_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(third_response.data["results"]), 2)
        self.assertIsNone(third_response.data["next"])
