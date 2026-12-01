from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, override_settings
from django.urls import resolve
from rest_framework.test import APITestCase

from .models import Company, CompanyTranslation, Review
from .views import CompanyReviewDetailView, CompanyReviewListCreateView, CompanyViewSet


class CompaniesURLTests(SimpleTestCase):
    def test_company_list_url(self):
        match = resolve("/api/companies/")
        self.assertIs(match.func.cls, CompanyViewSet)

    def test_company_reviews_url(self):
        match = resolve("/api/companies/1/reviews/")
        self.assertIs(match.func.view_class, CompanyReviewListCreateView)

    def test_company_review_detail_url(self) -> None:
        match = resolve("/api/companies/1/reviews/2/")

        self.assertIs(
            match.func.view_class,
            CompanyReviewDetailView,
        )


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "companies-tests",
        }
    }
)
class CompanyReviewCRUDTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()

        cls.employer = User.objects.create_user(
            username="employer_test",
            email="employer@test.com",
            password="TestPassword123!",
            role="employer",
        )

        cls.other_employer = User.objects.create_user(
            username="other_employer_test",
            email="other@test.com",
            password="TestPassword123!",
            role="employer",
        )

        cls.reviewer = User.objects.create_user(
            username="reviewer_test",
            email="reviewer@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Test Company",
            description="Company for testing.",
            location="Almaty",
            industry="IT",
        )

    def test_company_list(self) -> None:
        response = self.client.get("/api/companies/")

        self.assertEqual(response.status_code, 200)

    def test_company_detail(self) -> None:
        url = f"/api/companies/{self.company.id}/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

    def test_company_create(self) -> None:
        self.client.force_authenticate(user=self.employer)
        response = self.client.post(
            "/api/companies/",
            {
                "name": "New Company",
                "description": "New Description",
                "location": "Astana",
                "industry": "Finance",
            },
        )

        self.assertEqual(response.status_code, 201)

        company = Company.objects.get(name="New Company")
        self.assertEqual(company.owner, self.employer)

    def test_company_update(self) -> None:
        self.client.force_authenticate(user=self.employer)

        url = f"/api/companies/{self.company.id}/"
        response = self.client.patch(
            url,
            {"name": "Updated Company"},
        )

        self.assertEqual(response.status_code, 200)

        self.company.refresh_from_db()
        self.assertEqual(self.company.name, "Updated Company")

    def test_company_delete(self) -> None:
        self.client.force_authenticate(user=self.employer)

        url = f"/api/companies/{self.company.id}/"
        response = self.client.delete(url)

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Company.objects.filter(id=self.company.id).exists())

    def test_other_employer_cannot_update_company(self) -> None:
        self.client.force_authenticate(user=self.other_employer)

        url = f"/api/companies/{self.company.id}/"

        response = self.client.patch(
            url,
            {"name": "Unauthorized Change"},
        )

        self.assertEqual(response.status_code, 403)

    def test_review_create(self) -> None:
        self.client.force_authenticate(user=self.reviewer)

        url = f"/api/companies/{self.company.id}/reviews/"
        response = self.client.post(
            url,
            {
                "rating": 5,
                "comment": "Great company",
            },
        )

        self.assertEqual(response.status_code, 201)

        review = Review.objects.get(
            company=self.company,
            user=self.reviewer,
        )

        self.assertEqual(review.rating, 5)

    def test_review_list(self) -> None:
        Review.objects.create(
            company=self.company,
            user=self.reviewer,
            rating=4,
            comment="Good company",
        )

        url = f"/api/companies/{self.company.id}/reviews/"
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

    def test_review_detail(self) -> None:
        review = Review.objects.create(
            company=self.company,
            user=self.reviewer,
            rating=4,
            comment="Good company",
        )

        url = f"/api/companies/{self.company.id}/reviews/{review.id}/"

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)

    def test_review_update(self) -> None:
        review = Review.objects.create(
            company=self.company,
            user=self.reviewer,
            rating=4,
            comment="Good company",
        )

        self.client.force_authenticate(user=self.reviewer)

        url = f"/api/companies/{self.company.id}/reviews/{review.id}/"

        response = self.client.patch(
            url,
            {"rating": 5},
        )

        self.assertEqual(response.status_code, 200)

        review.refresh_from_db()
        self.assertEqual(review.rating, 5)

    def test_review_delete(self) -> None:
        review = Review.objects.create(
            company=self.company,
            user=self.reviewer,
            rating=3,
            comment="Average company",
        )

        self.client.force_authenticate(user=self.reviewer)

        url = f"/api/companies/{self.company.id}/reviews/{review.id}/"

        response = self.client.delete(url)

        self.assertEqual(response.status_code, 204)

        self.assertFalse(Review.objects.filter(id=review.id).exists())

    def test_review_invalid_rating(self) -> None:
        self.client.force_authenticate(user=self.reviewer)

        url = f"/api/companies/{self.company.id}/reviews/"

        response = self.client.post(
            url,
            {
                "rating": 10,
                "comment": "Invalid rating",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_staff_can_update_company(self) -> None:
        self.other_employer.is_staff = True
        self.other_employer.save()

        self.client.force_authenticate(user=self.other_employer)

        response = self.client.patch(
            f"/api/companies/{self.company.id}/",
            {"name": "Admin Updated Company"},
        )

        self.assertEqual(response.status_code, 200)

    def test_staff_can_delete_review(self) -> None:
        review = Review.objects.create(
            company=self.company,
            user=self.reviewer,
            rating=4,
            comment="Good company",
        )

        self.other_employer.is_staff = True
        self.other_employer.save()

        self.client.force_authenticate(user=self.other_employer)

        response = self.client.delete(
            f"/api/companies/{self.company.id}/reviews/{review.id}/"
        )

        self.assertEqual(response.status_code, 204)

        self.assertFalse(Review.objects.filter(pk=review.pk).exists())

    def test_other_user_cannot_edit_review(self) -> None:
        review = Review.objects.create(
            company=self.company,
            user=self.reviewer,
            rating=4,
            comment="Good company",
        )

        self.client.force_authenticate(user=self.other_employer)

        response = self.client.patch(
            f"/api/companies/{self.company.id}/reviews/{review.id}/",
            {"rating": 1},
        )

        self.assertEqual(response.status_code, 403)

    def test_company_russian_translation(self) -> None:
        CompanyTranslation.objects.create(
            company=self.company,
            language="ru",
            name="Тестовая компания",
            description="Описание на русском языке",
        )
        response = self.client.get(
            f"/api/companies/{self.company.id}/",
            HTTP_ACCEPT_LANGUAGE="ru",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["name"],
            "Тестовая компания",
        )
        self.assertEqual(
            response.data["description"],
            "Описание на русском языке",
        )

    def test_company_kazakh_translation(self) -> None:
        CompanyTranslation.objects.create(
            company=self.company,
            language="kk",
            name="Сынақ компаниясы",
            description="Қазақ тіліндегі сипаттама",
        )

        response = self.client.get(
            f"/api/companies/{self.company.id}/",
            HTTP_ACCEPT_LANGUAGE="kk",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["description"],
            "Қазақ тіліндегі сипаттама",
        )

    def test_company_translation_fallback(self) -> None:
        cache.clear()

        response = self.client.get(
            f"/api/companies/{self.company.id}/",
            HTTP_ACCEPT_LANGUAGE="ru",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["name"],
            self.company.name,
        )

    def test_company_validation_message_in_russian(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.post(
            "/api/companies/",
            {
                "name": "A",
                "description": "Test description",
                "location": "Almaty",
                "industry": "IT",
            },
            HTTP_ACCEPT_LANGUAGE="ru",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("name", response.data)
        self.assertIn(
            "Название компании",
            str(response.data["name"]),
        )

    def test_review_validation_message_in_kazakh(self) -> None:
        self.client.force_authenticate(user=self.reviewer)

        response = self.client.post(
            f"/api/companies/{self.company.id}/reviews/",
            {
                "rating": 10,
                "comment": "Test review",
            },
            HTTP_ACCEPT_LANGUAGE="kk",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("rating", response.data)
        self.assertIn(
            "Баға",
            str(response.data["rating"]),
        )
