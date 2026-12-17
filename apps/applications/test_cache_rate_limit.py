from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.companies.models import Company
from apps.vacancies.models import JobCategory, Vacancy

from .models import Application, Resume


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "applications-cache-rate-tests",
        }
    }
)
class ApplicationCacheRateLimitTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

        User = get_user_model()

        self.employer = User.objects.create_user(
            username="cache_employer",
            email="cache_employer@test.com",
            password="TestPassword123!",
            role="employer",
        )

        self.job_seeker = User.objects.create_user(
            username="cache_seeker",
            email="cache_seeker@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        self.company = Company.objects.create(
            owner=self.employer,
            name="Cache Company",
            description="Test description",
            location="Almaty",
            industry="IT",
        )

        self.category = JobCategory.objects.create(name="Cache Category")

        self.vacancy = Vacancy.objects.create(
            company=self.company,
            category=self.category,
            title="Python Developer",
            description="Build REST APIs",
        )

        self.resume = Resume.objects.create(
            user=self.job_seeker,
            title="Cache CV",
        )

        self.application = Application.objects.create(
            user=self.job_seeker,
            vacancy=self.vacancy,
            resume=self.resume,
            cover_letter="Hello!",
        )

    def test_application_list_is_cached(self):
        self.client.force_authenticate(user=self.job_seeker)

        first = self.client.get("/api/applications/")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first["X-Cache"], "MISS")

        second = self.client.get("/api/applications/")
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second["X-Cache"], "HIT")

    def test_application_detail_is_cached(self):
        self.client.force_authenticate(user=self.job_seeker)
        url = f"/api/applications/{self.application.pk}/"

        first = self.client.get(url)
        self.assertEqual(first["X-Cache"], "MISS")

        second = self.client.get(url)
        self.assertEqual(second["X-Cache"], "HIT")
        self.assertEqual(second.data["cover_letter"], "Hello!")

    def test_cache_invalidated_after_update(self):
        self.client.force_authenticate(user=self.job_seeker)
        url = f"/api/applications/{self.application.pk}/"

        first = self.client.get(url)
        self.assertEqual(first.data["cover_letter"], "Hello!")

        with self.captureOnCommitCallbacks(execute=True):
            self.application.cover_letter = "Updated letter"
            self.application.save(update_fields=["cover_letter"])

        second = self.client.get(url)
        self.assertEqual(second["X-Cache"], "MISS")
        self.assertEqual(second.data["cover_letter"], "Updated letter")

    def test_employer_cache_invalidated_after_status_change(self):
        self.client.force_authenticate(user=self.employer)
        url = f"/api/applications/{self.application.pk}/"

        first = self.client.get(url)
        self.assertEqual(first.data["status"], "applied")

        with (
            patch("celery.app.task.Task.delay"),
            self.captureOnCommitCallbacks(execute=True),
        ):
            response = self.client.post(
                f"/api/applications/{self.application.pk}/status/",
                {"status": "viewed"},
            )
        self.assertEqual(response.status_code, 200)

        second = self.client.get(url)
        self.assertEqual(second.data["status"], "viewed")

    def test_users_do_not_share_cache(self):
        self.client.force_authenticate(user=self.job_seeker)
        seeker_response = self.client.get("/api/applications/")
        self.assertEqual(len(seeker_response.data["results"]), 1)

        other = get_user_model().objects.create_user(
            username="cache_other",
            email="cache_other@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )
        self.client.force_authenticate(user=other)
        other_response = self.client.get("/api/applications/")

        self.assertEqual(other_response["X-Cache"], "MISS")
        self.assertEqual(len(other_response.data["results"]), 0)

    def test_create_rate_limit_returns_429(self):
        self.client.force_authenticate(user=self.job_seeker)

        vacancies = [
            Vacancy.objects.create(
                company=self.company,
                category=self.category,
                title=f"Vacancy #{i}",
                description="Valid description",
            )
            for i in range(11)
        ]

        for vacancy in vacancies[:10]:
            response = self.client.post(
                "/api/applications/",
                {"vacancy": vacancy.id, "resume": self.resume.id},
            )
            self.assertEqual(response.status_code, 201)

        blocked = self.client.post(
            "/api/applications/",
            {"vacancy": vacancies[10].id, "resume": self.resume.id},
        )
        self.assertEqual(blocked.status_code, 429)
