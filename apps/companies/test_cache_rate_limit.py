from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from .models import Company


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "companies-cache-rate-tests",
        }
    }
)
class CompanyCacheRateLimitTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

        User = get_user_model()
        self.employer = User.objects.create_user(
            username="cache_employer",
            password="TestPassword123!",
            role="employer",
        )

        self.company = Company.objects.create(
            owner=self.employer,
            name="Cache Test Company",
            description="Test description",
            location="Almaty",
            industry="IT",
        )

    def test_company_rate_limit_returns_429(self):
        for _ in range(100):
            response = self.client.get("/api/companies/")
            self.assertEqual(response.status_code, 200)

        response = self.client.get("/api/companies/")
        self.assertEqual(response.status_code, 429)

    def test_company_detail_cache_invalidation(self):
        url = f"/api/companies/{self.company.pk}/"

        first_response = self.client.get(url)
        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(
            first_response.data["name"],
            "Cache Test Company",
        )

        with self.captureOnCommitCallbacks(execute=True):
            self.company.name = "Updated Cache Company"
            self.company.save(update_fields=["name"])

        second_response = self.client.get(url)

        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(
            second_response.data["name"],
            "Updated Cache Company",
        )

    def test_company_list_cache_invalidation(self):
        first_response = self.client.get("/api/companies/")
        self.assertEqual(first_response.status_code, 200)

        with self.captureOnCommitCallbacks(execute=True):
            self.company.name = "New Company Name"
            self.company.save(update_fields=["name"])

        second_response = self.client.get("/api/companies/")
        self.assertEqual(second_response.status_code, 200)
        self.assertEqual(
            second_response.data["results"][0]["name"],
            "New Company Name",
        )

    def test_review_cache_invalidation_crud(self):
        from unittest.mock import patch

        from .models import Review

        url = f"/api/companies/{self.company.pk}/reviews/"

        first = self.client.get(url)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(len(first.data["results"]), 0)

        with (
            patch("celery.app.task.Task.apply_async"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            review = Review.objects.create(
                company=self.company,
                user=self.employer,
                rating=4,
            )

        after_create = self.client.get(url)
        self.assertEqual(after_create.status_code, 200)
        self.assertEqual(len(after_create.data["results"]), 1)

        with self.captureOnCommitCallbacks(execute=True):
            review.rating = 5
            review.save(update_fields=["rating"])

        after_update = self.client.get(url)
        self.assertEqual(after_update.data["results"][0]["rating"], 5)

        with self.captureOnCommitCallbacks(execute=True):
            review.delete()

        after_delete = self.client.get(url)
        self.assertEqual(len(after_delete.data["results"]), 0)

    def test_translation_invalidates_cache(self):
        from .models import CompanyTranslation

        url = f"/api/companies/{self.company.pk}/"

        first = self.client.get(url, HTTP_ACCEPT_LANGUAGE="ru")
        self.assertEqual(first.status_code, 200)

        with self.captureOnCommitCallbacks(execute=True):
            CompanyTranslation.objects.create(
                company=self.company,
                language="ru",
                name="Компания на русском",
                description="Описание",
            )

        fresh = self.client.get(url, HTTP_ACCEPT_LANGUAGE="ru")
        self.assertEqual(fresh.status_code, 200)
        self.assertEqual(fresh.data["name"], "Компания на русском")

    def test_review_list_rate_limit_429(self):
        url = f"/api/companies/{self.company.pk}/reviews/"

        for _ in range(30):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 429)

    def test_review_create_rate_limit_429(self):
        from django.contrib.auth import get_user_model

        User = get_user_model()
        reviewer = User.objects.create_user(
            username="limit_reviewer",
            email="limit_reviewer@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        self.client.force_authenticate(user=reviewer)
        url = f"/api/companies/{self.company.pk}/reviews/"

        for _ in range(10):
            response = self.client.post(url, {}, format="json")
            self.assertNotEqual(response.status_code, 429)

        blocked = self.client.post(url, {}, format="json")
        self.assertEqual(blocked.status_code, 429)

    def test_cache_expiration_settings(self):
        from django.conf import settings

        self.assertEqual(settings.COMPANY_CACHE_TIMEOUT, 300)
        self.assertEqual(settings.COMPANY_REVIEW_CACHE_TIMEOUT, 120)
