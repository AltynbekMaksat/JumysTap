from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.companies.models import Company
from .models import JobCategory, Vacancy


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
class VacancyRegressionTests(APITestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner", email="owner@test.com", role="employer")
        self.other = User.objects.create_user(username="other", email="other@test.com", role="employer")
        self.company = Company.objects.create(owner=self.owner, name="First", industry="IT", location="Almaty", description="Test")
        self.foreign_company = Company.objects.create(owner=self.other, name="Second", industry="IT", location="Almaty", description="Test")
        self.category = JobCategory.objects.create(name="IT")
        self.vacancy = Vacancy.objects.create(company=self.company, category=self.category, title="Developer", description="Test")

    def test_vacancy_cannot_be_moved_to_foreign_company(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch(f"/api/vacancies/{self.vacancy.pk}/", {"company": self.foreign_company.pk})
        self.assertIn(response.status_code, (400, 403))
        self.vacancy.refresh_from_db()
        self.assertEqual(self.vacancy.company_id, self.company.pk)

    def test_invalid_category_filter_returns_400(self):
        response = self.client.get("/api/vacancies/?category=invalid")
        self.assertEqual(response.status_code, 400)
