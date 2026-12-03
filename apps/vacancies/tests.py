from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import resolve
from rest_framework.test import APITestCase

from apps.companies.models import Company
from .models import (
    JobCategory,
    JobCategoryTranslation,
    Vacancy,
    VacancyTranslation,
)
from .views import JobCategoryViewSet, VacancyViewSet

class VacancyCRUDTests(APITestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()

        cls.admin = User.objects.create_superuser(
            username="admin_vac",
            email="admin_vac@test.com",
            password="TestPassword123!",
        )
        cls.employer = User.objects.create_user(
            username="employer_vac",
            email="employer_vac@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.other_employer = User.objects.create_user(
            username="other_employer_vac",
            email="other_vac@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.job_seeker = User.objects.create_user(
            username="seeker_vac",
            email="seeker_vac@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )
        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Kaspi Lab",
            description="Fintech company",
            location="Almaty",
            industry="Fintech",
        )
        cls.category = JobCategory.objects.create(
            name="Backend Development",
            description="Server-side engineering",
        )
        cls.vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Python Django Developer",
            description="Build REST APIs with Django.",
            requirements="Python, Django, PostgreSQL",
            employment_type=Vacancy.EmploymentType.FULL_TIME,
            work_type=Vacancy.WorkType.HYBRID,
            location="Almaty",
            salary_min="500000.00",
            salary_max="800000.00",
            is_active=True,
        )

    def test_routes_resolve(self) -> None:
        self.assertIs(resolve("/api/vacancies/").func.cls, VacancyViewSet)
        self.assertIs(resolve("/api/vacancies/categories/").func.cls, JobCategoryViewSet)

    def test_job_category_crud(self) -> None:

        resp = self.client.get("/api/vacancies/categories/")
        self.assertEqual(resp.status_code, 200)


        self.client.force_authenticate(user=self.admin)
        resp = self.client.post(
            "/api/vacancies/categories/",
            {"name": "Mobile Development", "description": "Flutter and iOS"},
        )
        self.assertEqual(resp.status_code, 201)
        cat_id = resp.data["id"]


        resp = self.client.get(f"/api/vacancies/categories/{cat_id}/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["name"], "Mobile Development")


        resp = self.client.patch(
            f"/api/vacancies/categories/{cat_id}/",
            {"description": "Cross-platform mobile apps"},
        )
        self.assertEqual(resp.status_code, 200)


        resp = self.client.delete(f"/api/vacancies/categories/{cat_id}/")
        self.assertEqual(resp.status_code, 204)

    def test_vacancy_crud_and_validation(self) -> None:
        self.client.force_authenticate(user=self.employer)


        bad_resp = self.client.post(
            "/api/vacancies/",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Go Developer",
                "description": "Microservices in Go",
                "salary_min": "900000.00",
                "salary_max": "400000.00",
            },
        )
        self.assertEqual(bad_resp.status_code, 400)
        self.assertIn("salary_max", bad_resp.data)


        create_resp = self.client.post(
            "/api/vacancies/",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Go Backend Engineer",
                "description": "High-load backend services",
                "employment_type": "full_time",
                "work_type": "remote",
                "location": "Almaty",
                "salary_min": "600000.00",
                "salary_max": "1000000.00",
            },
        )
        self.assertEqual(create_resp.status_code, 201)
        vac_id = create_resp.data["id"]

        detail_resp = self.client.get(f"/api/vacancies/{vac_id}/")
        self.assertEqual(detail_resp.status_code, 200)
        self.assertEqual(detail_resp.data["company_name"], "Kaspi Lab")

        patch_resp = self.client.patch(
            f"/api/vacancies/{vac_id}/",
            {"title": "Senior Go Backend Engineer"},
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.data["title"], "Senior Go Backend Engineer")

        del_resp = self.client.delete(f"/api/vacancies/{vac_id}/")
        self.assertEqual(del_resp.status_code, 204)

    def test_vacancy_search_and_filters(self) -> None:
        resp = self.client.get(
            f"/api/vacancies/?search=Django&category={self.category.id}&work_type=hybrid&salary_min=450000"
        )
        self.assertEqual(resp.status_code, 200)
        results = resp.data["results"] if isinstance(resp.data, dict) else resp.data
        self.assertEqual(len(results), 1, f"Response data: {resp.data}")
        self.assertEqual(results[0]["id"], self.vacancy.id)

        empty_resp = self.client.get("/api/vacancies/?work_type=remote")
        self.assertEqual(empty_resp.status_code, 200)
        empty_results = (
            empty_resp.data["results"]
            if isinstance(empty_resp.data, dict)
            else empty_resp.data
        )
        self.assertEqual(len(empty_results), 0)

class VacancyPermissionTests(APITestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()

        cls.admin = User.objects.create_superuser(
            username="admin_perm",
            email="admin_perm@test.com",
            password="TestPassword123!",
        )
        cls.owner = User.objects.create_user(
            username="owner_perm",
            email="owner_perm@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.other_employer = User.objects.create_user(
            username="other_emp_perm",
            email="other_emp_perm@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.job_seeker = User.objects.create_user(
            username="seeker_perm",
            email="seeker_perm@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        cls.company = Company.objects.create(
            owner=cls.owner,
            name="Freedom Dev",
            description="Tech division",
            location="Almaty",
            industry="IT",
        )
        cls.category = JobCategory.objects.create(
            name="Data Engineering",
            description="Pipelines and warehouses",
        )
        cls.vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Data Engineer",
            description="Build ETL pipelines",
            is_active=True,
        )

    def test_anonymous_and_job_seeker_read_only(self) -> None:

        self.assertEqual(self.client.get("/api/vacancies/").status_code, 200)
        self.assertEqual(
            self.client.get(f"/api/vacancies/{self.vacancy.id}/").status_code,
            200,
        )
        self.assertEqual(self.client.get("/api/vacancies/categories/").status_code, 200)

        self.client.force_authenticate(user=self.job_seeker)
        self.assertEqual(self.client.get("/api/vacancies/").status_code, 200)

        create_resp = self.client.post(
            "/api/vacancies/",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Blocked Vacancy",
                "description": "Should fail",
            },
        )
        self.assertEqual(create_resp.status_code, 403)

        patch_resp = self.client.patch(
            f"/api/vacancies/{self.vacancy.id}/",
            {"title": "Hacked Title"},
        )
        self.assertEqual(patch_resp.status_code, 403)

    def test_other_employer_cannot_modify_or_create_for_foreign_company(self) -> None:
        self.client.force_authenticate(user=self.other_employer)

        create_resp = self.client.post(
            "/api/vacancies/",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Foreign Company Vacancy",
                "description": "Should be forbidden",
            },
        )
        self.assertEqual(create_resp.status_code, 403)

        patch_resp = self.client.patch(
            f"/api/vacancies/{self.vacancy.id}/",
            {"title": "Unauthorized Edit"},
        )
        self.assertEqual(patch_resp.status_code, 403)

        del_resp = self.client.delete(f"/api/vacancies/{self.vacancy.id}/")
        self.assertEqual(del_resp.status_code, 403)

    def test_company_owner_and_admin_can_manage(self) -> None:
        self.client.force_authenticate(user=self.owner)
        patch_resp = self.client.patch(
            f"/api/vacancies/{self.vacancy.id}/",
            {"title": "Senior Data Engineer"},
        )
        self.assertEqual(patch_resp.status_code, 200)
        self.assertEqual(patch_resp.data["title"], "Senior Data Engineer")

        cat_resp = self.client.post(
            "/api/vacancies/categories/",
            {"name": "QA Automation"},
        )
        self.assertEqual(cat_resp.status_code, 403)

        self.client.force_authenticate(user=self.admin)
        admin_cat_resp = self.client.post(
            "/api/vacancies/categories/",
            {"name": "QA Automation"},
        )
        self.assertEqual(admin_cat_resp.status_code, 201)

@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "vacancies-i18n-tests",
        }
    }
)
class VacancyMultilingualTests(APITestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()
        cls.employer = User.objects.create_user(
            username="emp_i18n",
            email="emp_i18n@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.seeker_kk = User.objects.create_user(
            username="seeker_kk",
            email="seeker_kk@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )
        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Qazaq Tech",
            description="IT company",
            location="Almaty",
            industry="IT",
        )
        cls.category = JobCategory.objects.create(
            name="Software Engineering",
            description="Building software products",
        )
        JobCategoryTranslation.objects.create(
            category=cls.category,
            language="ru",
            name="Разработка ПО",
            description="Создание программных продуктов",
        )
        JobCategoryTranslation.objects.create(
            category=cls.category,
            language="kk",
            name="Бағдарламалық жасақтама әзірлеу",
            description="Бағдарламалық өнімдер жасау",
        )

        cls.vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Backend Developer",
            description="Develop scalable APIs",
            requirements="Python, Django",
            is_active=True,
        )
        VacancyTranslation.objects.create(
            vacancy=cls.vacancy,
            language="ru",
            title="Бэкенд-разработчик",
            description="Разработка масштабируемых API",
            requirements="Python, Django, PostgreSQL",
        )
        VacancyTranslation.objects.create(
            vacancy=cls.vacancy,
            language="kk",
            title="Бэкенд-әзірлеуші",
            description="Масштабталатын API әзірлеу",
            requirements="Python, Django, PostgreSQL",
        )

    def test_accept_language_header_translates_vacancy_and_category(self) -> None:
        resp_ru = self.client.get(
            f"/api/vacancies/{self.vacancy.id}/",
            HTTP_ACCEPT_LANGUAGE="ru-RU,ru;q=0.9",
        )
        self.assertEqual(resp_ru.status_code, 200)
        self.assertEqual(resp_ru.data["title"], "Бэкенд-разработчик")
        self.assertEqual(resp_ru.data["description"], "Разработка масштабируемых API")
        self.assertEqual(resp_ru.data["category_name"], "Разработка ПО")

    def test_user_preferred_language_and_translated_errors(self) -> None:
        self.client.force_authenticate(user=self.seeker_kk)

        resp_kk = self.client.get(f"/api/vacancies/{self.vacancy.id}/?lang=kk")
        self.assertEqual(resp_kk.status_code, 200)
        self.assertEqual(resp_kk.data["title"], "Бэкенд-әзірлеуші")
        self.assertEqual(resp_kk.data["category_name"], "Бағдарламалық жасақтама әзірлеу")

        forbidden_resp = self.client.post(
            "/api/vacancies/?lang=kk",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Blocked",
                "description": "Blocked",
            },
        )
        self.assertEqual(forbidden_resp.status_code, 403)
        self.assertIn("жұмыс берушілер", str(forbidden_resp.data["detail"]))