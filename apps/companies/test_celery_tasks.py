from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

from .tasks import (
    notify_owner_new_review,
    notify_owner_verification_result,
    remind_admins_pending_verifications,
)


class CompanyCeleryTaskTests(SimpleTestCase):
    @patch("apps.companies.tasks.send_once")
    @patch("apps.companies.tasks.Review.objects")
    def test_new_review_notification(self, objects, send_once):
        owner = SimpleNamespace(email="owner@example.com")
        company = SimpleNamespace(
            name="Test Company",
            owner=owner,
        )
        review = SimpleNamespace(
            pk=1,
            company=company,
            rating=5,
            comment="Excellent",
        )

        objects.select_related.return_value.filter.return_value.first.return_value = (
            review
        )
        send_once.return_value = "sent"

        result = notify_owner_new_review.run(1)

        self.assertEqual(result, "sent")
        send_once.assert_called_once()

    @patch("apps.companies.tasks.send_once")
    @patch("apps.companies.tasks.CompanyVerification.objects")
    def test_verification_notification(self, objects, send_once):
        owner = SimpleNamespace(email="owner@example.com")
        company = SimpleNamespace(
            name="Test Company",
            owner=owner,
        )
        verification = SimpleNamespace(
            pk=2,
            company=company,
            status="approved",
        )

        objects.select_related.return_value.filter.return_value.first.return_value = (
            verification
        )
        send_once.return_value = "sent"

        result = notify_owner_verification_result.run(
            2,
            "approved",
        )

        self.assertEqual(result, "sent")
        send_once.assert_called_once()

    @patch("apps.companies.tasks.send_once")
    @patch("apps.companies.tasks.CompanyVerification.objects")
    def test_changed_verification_result_is_ignored(
        self,
        objects,
        send_once,
    ):
        verification = SimpleNamespace(status="rejected")

        objects.select_related.return_value.filter.return_value.first.return_value = (
            verification
        )

        result = notify_owner_verification_result.run(
            2,
            "approved",
        )

        self.assertEqual(result, "status_changed")
        send_once.assert_not_called()

    @patch("apps.companies.tasks.CompanyVerification.objects")
    def test_no_pending_verifications(self, objects):
        objects.filter.return_value.count.return_value = 0

        result = remind_admins_pending_verifications.run()

        self.assertEqual(result, 0)
