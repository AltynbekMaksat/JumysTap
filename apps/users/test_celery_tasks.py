from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from .tasks import (
    remind_incomplete_profiles,
    send_profile_completion_reminder,
    send_welcome_email,
)


class UserCeleryTaskTests(SimpleTestCase):

    @patch("apps.users.tasks.send_user_email")
    @patch("apps.users.tasks.User.objects")
    def test_welcome_email(self, objects, send_user_email):
        user = SimpleNamespace(
            pk=1,
            email="user@example.com",
            first_name="John",
            username="john",
        )

        objects.filter.return_value.first.return_value = user
        send_user_email.return_value = "sent"

        result = send_welcome_email.run(1)

        self.assertEqual(result, "sent")
        send_user_email.assert_called_once()

    @patch("apps.users.tasks.User.objects")
    def test_welcome_email_user_not_found(self, objects):
        objects.filter.return_value.first.return_value = None

        result = send_welcome_email.run(999)

        self.assertEqual(result, "not_found")

    @patch("apps.users.tasks.send_user_email")
    @patch("apps.users.tasks.JobSeekerProfile.objects")
    @patch("apps.users.tasks.User.objects")
    def test_profile_completion_reminder(
        self,
        user_objects,
        profile_objects,
        send_user_email,
    ):
        user = SimpleNamespace(
            pk=1,
            email="user@example.com",
            first_name="John",
            username="john",
        )

        profile = SimpleNamespace(
            phone="",
            location="Almaty",
            bio="",
        )

        user_objects.filter.return_value.first.return_value = user
        profile_objects.filter.return_value.first.return_value = profile
        send_user_email.return_value = "sent"

        result = send_profile_completion_reminder.run(1)

        self.assertEqual(result, "sent")
        send_user_email.assert_called_once()

    @patch("apps.users.tasks.JobSeekerProfile.objects")
    @patch("apps.users.tasks.User.objects")
    def test_profile_not_found(self, user_objects, profile_objects):
        user = SimpleNamespace(
            pk=1,
            email="user@example.com",
        )

        user_objects.filter.return_value.first.return_value = user
        profile_objects.filter.return_value.first.return_value = None

        result = send_profile_completion_reminder.run(1)

        self.assertEqual(result, "profile_not_found")

    @patch("apps.users.tasks.JobSeekerProfile.objects")
    @patch("apps.users.tasks.User.objects")
    def test_complete_profile(
        self,
        user_objects,
        profile_objects,
    ):
        user = SimpleNamespace(pk=1)

        profile = SimpleNamespace(
            phone="+77001234567",
            location="Almaty",
            bio="Python developer",
        )

        user_objects.filter.return_value.first.return_value = user
        profile_objects.filter.return_value.first.return_value = profile

        result = send_profile_completion_reminder.run(1)

        self.assertEqual(result, "profile_complete")

    @patch("apps.users.tasks.send_profile_completion_reminder")
    @patch("apps.users.tasks.JobSeekerProfile.objects")
    def test_periodic_incomplete_profile_reminder(
        self,
        profile_objects,
        reminder_task,
    ):
        profile = SimpleNamespace(user_id=1)

        (
            profile_objects
            .select_related.return_value
            .filter.return_value
            .exclude.return_value
            .filter.return_value
        ) = [profile]

        reminder_task.run.return_value = "sent"

        result = remind_incomplete_profiles.run()

        self.assertEqual(result, 1)
        reminder_task.run.assert_called_once_with(1)

    @patch("apps.users.tasks.JobSeekerProfile.objects")
    def test_no_incomplete_profiles(self, profile_objects):
        (
            profile_objects
            .select_related.return_value
            .filter.return_value
            .exclude.return_value
            .filter.return_value
        ) = []

        result = remind_incomplete_profiles.run()

        self.assertEqual(result, 0)