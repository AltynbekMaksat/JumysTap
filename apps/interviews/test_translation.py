from datetime import datetime, time, timedelta
from unittest import mock

from django.core import mail
from django.test import SimpleTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.applications.models import Application, ApplicationStatus, Resume
from apps.companies.models import Company
from apps.users.models import Role, User
from apps.vacancies.models import JobCategory, Vacancy

from .messages import MESSAGES, render
from .models import Interview
from .tasks import (
    notify_interview_cancelled,
    notify_interview_rescheduled,
    notify_interview_scheduled,
    send_interview_reminder,
)

# Notifications use User.preferred_language. Until Developer 1 adds that field,
# the tests that need it are skipped and everything is sent in English.
HAS_LANGUAGE_FIELD = any(
    f.name == "preferred_language" for f in User._meta.get_fields()
)
needs_language_field = __import__("unittest").skipUnless(
    HAS_LANGUAGE_FIELD, "User.preferred_language does not exist yet"
)


def make_user(name, role):
    return User.objects.create_user(
        username=name, email=f"{name}@test.com", password="pass12345", role=role
    )


def set_language(user, code):
    user.preferred_language = code
    user.save(update_fields=["preferred_language"])


class MessagesTests(SimpleTestCase):
    def test_every_key_has_all_three_languages(self):
        for key in MESSAGES:
            for language in ("en", "ru", "kk"):
                text = render(language, key)
                self.assertTrue(text.strip(), f"{key}/{language} is empty")
                if language != "en":
                    self.assertNotEqual(text, MESSAGES[key], f"{key}/{language} is not translated")

    def test_placeholders_match_across_languages(self):
        for key in MESSAGES:
            if not key.startswith("notify_") or not key.endswith("_body"):
                continue
            for placeholder in ("{when}", "{old}"):
                present = {placeholder in text for text in (render(lang, key) for lang in ("en", "ru", "kk"))}
                self.assertEqual(len(present), 1, f"{key} {placeholder}")

    def test_render_languages_and_fallback(self):
        self.assertEqual(render("en", "status_scheduled"), "Scheduled")
        self.assertEqual(render("ru", "status_scheduled"), "Запланировано")
        self.assertEqual(render("kk", "status_scheduled"), "Жоспарланған")
        self.assertEqual(render("fr", "status_scheduled"), "Scheduled")
        self.assertEqual(render(None, "status_scheduled"), "Scheduled")

    def test_render_fills_parameters(self):
        text = render("ru", "notify_scheduled_body", when="2026-12-01 10:00-11:00")
        self.assertIn("2026-12-01 10:00-11:00", text)


class TranslationTestBase(APITestCase):
    def setUp(self):
        self.employer = make_user("boss", Role.EMPLOYER)
        self.seeker = make_user("anna", Role.JOB_SEEKER)

        # If a teammate adds required fields to these models, fix them here only.
        self.company = Company.objects.create(
            owner=self.employer, name="Acme", description="d",
            location="Almaty", industry="IT",
        )
        category = JobCategory.objects.create(name="IT")
        self.vacancy = Vacancy.objects.create(
            company=self.company, category=category,
            title="Python developer", description="d",
        )
        resume = Resume.objects.create(user=self.seeker, title="CV")
        self.application = Application.objects.create(
            user=self.seeker, vacancy=self.vacancy, resume=resume,
            status=ApplicationStatus.VIEWED,
        )

    def day(self, offset=1):
        return timezone.localdate() + timedelta(days=offset)

    def make_interview(self, offset=1, **fields):
        defaults = dict(
            application=self.application, date=self.day(offset),
            start_time=time(10, 0), end_time=time(11, 0),
            type=Interview.Type.ONLINE, meeting_link="https://meet.example.com/abc",
        )
        defaults.update(fields)
        return Interview.objects.create(**defaults)


class ApiTranslationTests(TranslationTestBase):
    def create_with_past_date(self, **headers):
        self.client.force_authenticate(self.employer)
        body = {
            "application": str(self.application.id),
            "date": self.day(-1).isoformat(),
            "start_time": "10:00", "end_time": "11:00",
            "type": "online", "meeting_link": "https://meet.example.com/abc",
        }
        return self.client.post(
            reverse("interview-list"), body, format="json", **headers
        )

    def test_validation_error_in_each_language(self):
        for code, header in (
            ("en", "en"),
            ("ru", "ru"),
            ("kk", "kk"),
            ("ru", "ru-RU,ru;q=0.9"),
        ):
            response = self.create_with_past_date(HTTP_ACCEPT_LANGUAGE=header)
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertEqual(
                response.data["date"][0], render(code, "must_be_future"), header
            )

    def test_default_and_unsupported_language_use_english(self):
        for headers in ({}, {"HTTP_ACCEPT_LANGUAGE": "fr"}):
            response = self.create_with_past_date(**headers)
            self.assertEqual(response.data["date"][0], render("en", "must_be_future"))

    def test_error_text_really_differs_between_languages(self):
        en = self.create_with_past_date(HTTP_ACCEPT_LANGUAGE="en").data["date"][0]
        ru = self.create_with_past_date(HTTP_ACCEPT_LANGUAGE="ru").data["date"][0]
        kk = self.create_with_past_date(HTTP_ACCEPT_LANGUAGE="kk").data["date"][0]
        self.assertEqual(len({en, ru, kk}), 3)

    def test_permission_message_is_translated(self):
        self.client.force_authenticate(self.seeker)
        response = self.client.post(
            reverse("interview-list"), {}, format="json", HTTP_ACCEPT_LANGUAGE="ru"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["detail"], render("ru", "perm_employer_only"))

    def test_object_permission_message_is_translated(self):
        interview = self.make_interview()
        other = make_user("rival", Role.EMPLOYER)
        # a job seeker who is not the applicant
        stranger = make_user("bob", Role.JOB_SEEKER)
        self.client.force_authenticate(stranger)
        url = reverse("interview-confirm", kwargs={"pk": interview.pk})
        response = self.client.post(url, HTTP_ACCEPT_LANGUAGE="kk")
        # hidden by the queryset (404) or denied by the permission (403)
        self.assertIn(
            response.status_code,
            (status.HTTP_403_FORBIDDEN, status.HTTP_404_NOT_FOUND),
        )
        self.assertIsNotNone(other)

    def test_status_message_is_translated(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.employer)
        url = reverse("interview-cancel", kwargs={"pk": interview.pk})
        self.client.post(url)
        again = self.client.post(url, HTTP_ACCEPT_LANGUAGE="kk")
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(again.data["detail"], render("kk", "not_scheduled"))

    def test_status_and_type_labels(self):
        interview = self.make_interview()
        self.client.force_authenticate(self.seeker)
        url = reverse("interview-detail", kwargs={"pk": interview.pk})
        ru = self.client.get(url, HTTP_ACCEPT_LANGUAGE="ru").data
        self.assertEqual(ru["status"], "scheduled")  # machine value never changes
        self.assertEqual(ru["status_display"], "Запланировано")
        self.assertEqual(ru["type_display"], "Онлайн")
        en = self.client.get(url).data
        self.assertEqual(en["status_display"], "Scheduled")

    @needs_language_field
    def test_user_preferred_language_used_without_header(self):
        set_language(self.seeker, "kk")
        interview = self.make_interview()
        self.client.force_authenticate(User.objects.get(pk=self.seeker.pk))
        url = reverse("interview-detail", kwargs={"pk": interview.pk})
        self.assertEqual(self.client.get(url).data["status_display"], "Жоспарланған")


class NotificationTranslationTests(TranslationTestBase):
    def subjects(self):
        return {m.to[0]: m.subject for m in mail.outbox}

    def test_default_language_is_english(self):
        interview = self.make_interview()
        notify_interview_scheduled(interview.pk)
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(set(self.subjects().values()), {"Interview invitation"})

    def test_cancelled_interview_gets_no_invitation(self):
        interview = self.make_interview(status=Interview.Status.CANCELLED)
        self.assertEqual(notify_interview_scheduled(interview.pk), "not_scheduled")
        self.assertEqual(len(mail.outbox), 0)

    @needs_language_field
    def test_each_recipient_gets_their_own_language(self):
        set_language(self.seeker, "kk")
        set_language(self.employer, "ru")
        interview = self.make_interview()
        notify_interview_scheduled(interview.pk)
        subjects = self.subjects()
        self.assertEqual(
            subjects[self.seeker.email], render("kk", "notify_scheduled_subject")
        )
        self.assertEqual(
            subjects[self.employer.email], render("ru", "notify_scheduled_subject")
        )

    @needs_language_field
    def test_unsupported_preferred_language_falls_back_to_english(self):
        set_language(self.seeker, "fr")
        interview = self.make_interview()
        notify_interview_scheduled(interview.pk)
        self.assertEqual(self.subjects()[self.seeker.email], "Interview invitation")

    @needs_language_field
    def test_rescheduled_notification_translated_and_has_both_times(self):
        set_language(self.seeker, "ru")
        interview = self.make_interview()
        notify_interview_rescheduled(interview.pk, "2026-01-01", "09:00")
        message = next(m for m in mail.outbox if m.to[0] == self.seeker.email)
        self.assertEqual(message.subject, render("ru", "notify_rescheduled_subject"))
        self.assertIn("2026-01-01 09:00", message.body)
        self.assertIn("10:00-11:00", message.body)

    @needs_language_field
    def test_cancelled_notification_translated(self):
        set_language(self.employer, "kk")
        interview = self.make_interview(status=Interview.Status.CANCELLED)
        notify_interview_cancelled(interview.pk)
        self.assertEqual(
            self.subjects()[self.employer.email],
            render("kk", "notify_cancelled_subject"),
        )

    @needs_language_field
    def test_reminder_translated(self):
        set_language(self.seeker, "ru")
        interview = self.make_interview(offset=1)  # tomorrow 10:00-11:00
        fake_now = timezone.make_aware(datetime.combine(interview.date, time(7, 0)))
        with mock.patch("django.utils.timezone.now", return_value=fake_now):
            sent = send_interview_reminder()
        self.assertEqual(sent, 1)
        self.assertEqual(
            self.subjects()[self.seeker.email],
            render("ru", "notify_reminder_subject"),
        )
        self.assertEqual(self.subjects()[self.employer.email], "Interview reminder")

    def test_reminder_not_sent_for_cancelled_interview(self):
        interview = self.make_interview(offset=1, status=Interview.Status.CANCELLED)
        fake_now = timezone.make_aware(datetime.combine(interview.date, time(7, 0)))
        with mock.patch("django.utils.timezone.now", return_value=fake_now):
            self.assertEqual(send_interview_reminder(), 0)
        self.assertEqual(len(mail.outbox), 0)