from django.contrib.auth import get_user_model
from django.core.cache import cache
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


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "vacancies-crud-tests",
        }
    }
)
class VacancyCRUDTests(APITestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()
        cls.admin = User.objects.create_superuser(
            username="admin_crud",
            email="admin_crud@test.com",
            password="TestPassword123!",
        )
        cls.employer = User.objects.create_user(
            username="emp_crud",
            email="emp_crud@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Kaspi Tech",
            description="Fintech engineering",
            location="Almaty",
            industry="FinTech",
        )
        cls.category = JobCategory.objects.create(
            name="Backend Development",
            description="Server-side engineering",
        )
        cls.vacancy_python = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Python Django Developer",
            description="Build REST APIs",
            requirements="Python, Django, PostgreSQL",
            employment_type="full_time",
            work_type="hybrid",
            location="Almaty",
            salary_min=600000,
            salary_max=900000,
            is_active=True,
        )
        cls.vacancy_go = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Go Microservices Engineer",
            description="High-load backend services",
            requirements="Go, Docker, Redis",
            employment_type="contract",
            work_type="remote",
            location="Remote",
            salary_min=1000000,
            salary_max=1500000,
            is_active=True,
        )

    def test_url_routing(self) -> None:
        self.assertEqual(resolve("/api/vacancies/").func.cls, VacancyViewSet)
        self.assertEqual(
            resolve("/api/vacancies/categories/").func.cls,
            JobCategoryViewSet,
        )

    def test_job_category_crud(self) -> None:
        cache.clear()
        resp = self.client.get("/api/vacancies/categories/")
        self.assertEqual(resp.status_code, 200)

        self.client.force_authenticate(user=self.admin)
        create_resp = self.client.post(
            "/api/vacancies/categories/",
            {"name": "DevOps & SRE", "description": "CI/CD and Kubernetes"},
        )
        self.assertEqual(create_resp.status_code, 201)
        category_id = create_resp.data["id"]

        patch_resp = self.client.patch(
            f"/api/vacancies/categories/{category_id}/",
            {"description": "Updated DevOps description"},
        )
        self.assertEqual(patch_resp.status_code, 200)

        del_resp = self.client.delete(f"/api/vacancies/categories/{category_id}/")
        self.assertEqual(del_resp.status_code, 204)

    def test_vacancy_crud_and_validation(self) -> None:
        cache.clear()
        self.client.force_authenticate(user=self.employer)

        # Invalid salary range -> 400
        bad_resp = self.client.post(
            "/api/vacancies/",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Invalid Salary Vacancy",
                "description": "Salary min > max",
                "salary_min": 900000,
                "salary_max": 500000,
            },
        )
        self.assertEqual(bad_resp.status_code, 400)

        # Valid create -> 201
        create_resp = self.client.post(
            "/api/vacancies/",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Junior Backend Engineer",
                "description": "Assist with API development",
                "employment_type": "internship",
                "work_type": "onsite",
                "location": "Almaty",
                "salary_min": 250000,
                "salary_max": 350000,
            },
        )
        self.assertEqual(create_resp.status_code, 201)
        vacancy_id = create_resp.data["id"]

        # Retrieve -> 200
        get_resp = self.client.get(f"/api/vacancies/{vacancy_id}/")
        self.assertEqual(get_resp.status_code, 200)
        self.assertEqual(get_resp.data["title"], "Junior Backend Engineer")

        # Update -> 200
        patch_resp = self.client.patch(
            f"/api/vacancies/{vacancy_id}/",
            {"salary_max": 400000},
        )
        self.assertEqual(patch_resp.status_code, 200)

        # Delete -> 204
        del_resp = self.client.delete(f"/api/vacancies/{vacancy_id}/")
        self.assertEqual(del_resp.status_code, 204)

    def test_vacancy_search_and_filters(self) -> None:
        cache.clear()
        resp = self.client.get(
            "/api/vacancies/",
            {"work_type": "remote", "salary_min": "950000"},
        )
        self.assertEqual(resp.status_code, 200)
        titles = [item["title"] for item in resp.data["results"]]
        self.assertIn("Go Microservices Engineer", titles)
        self.assertNotIn("Python Django Developer", titles)


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "vacancies-perm-tests",
        }
    }
)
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
        cache.clear()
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
        cache.clear()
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
        cache.clear()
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
        cache.clear()
        resp_ru = self.client.get(
            f"/api/vacancies/{self.vacancy.id}/",
            HTTP_ACCEPT_LANGUAGE="ru-RU,ru;q=0.9",
        )
        self.assertEqual(resp_ru.status_code, 200)
        self.assertEqual(resp_ru.data["title"], "Бэкенд-разработчик")
        self.assertEqual(resp_ru.data["description"], "Разработка масштабируемых API")
        self.assertEqual(resp_ru.data["category_name"], "Разработка ПО")

    def test_user_preferred_language_and_translated_errors(self) -> None:
        cache.clear()
        self.client.force_authenticate(user=self.seeker_kk)

        resp_kk = self.client.get(f"/api/vacancies/{self.vacancy.id}/?lang=kk")
        self.assertEqual(resp_kk.status_code, 200)
        self.assertEqual(resp_kk.data["title"], "Бэкенд-әзірлеуші")
        self.assertEqual(
            resp_kk.data["category_name"],
            "Бағдарламалық жасақтама әзірлеу",
        )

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


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "vacancies-cache-ratelimit-tests",
        }
    }
)
class VacancyCacheAndRateLimitTests(APITestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()
        cls.employer = User.objects.create_user(
            username="emp_cache",
            email="emp_cache@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Cache Corp",
            description="High-speed APIs",
            location="Almaty",
            industry="IT",
        )
        cls.category = JobCategory.objects.create(
            name="Cloud Architecture",
            description="Distributed systems",
        )
        cls.vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Cloud Architect",
            description="Design cloud infrastructure",
            is_active=True,
        )

    def test_vacancy_cache_population_and_invalidation(self) -> None:
        cache.clear()
        url = f"/api/vacancies/{self.vacancy.id}/"

        with self.assertNumQueries(3):
            first = self.client.get(url)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.data["title"], "Cloud Architect")
        self.assertEqual(first["X-Cache"], "MISS")

        with self.assertNumQueries(1):
            second = self.client.get(url)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.data["title"], "Cloud Architect")
        self.assertEqual(second["X-Cache"], "HIT")

        self.client.force_authenticate(user=self.employer)
        with self.captureOnCommitCallbacks(execute=True):
            patch_resp = self.client.patch(
                url,
                {"title": "Principal Cloud Architect"},
            )
        self.assertEqual(patch_resp.status_code, 200)

        self.client.force_authenticate(user=None)
        refreshed = self.client.get(url)
        self.assertEqual(refreshed.status_code, 200)
        self.assertEqual(refreshed.data["title"], "Principal Cloud Architect")

    def test_cached_vacancy_respects_current_visibility(self) -> None:
        cache.clear()
        url = f"/api/vacancies/{self.vacancy.id}/"

        first = self.client.get(url)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first["X-Cache"], "MISS")

        second = self.client.get(url)
        self.assertEqual(second["X-Cache"], "HIT")

        Vacancy.objects.filter(pk=self.vacancy.pk).update(is_active=False)

        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_rate_limiting_blocks_excess_create_requests(self) -> None:
        cache.clear()
        self.client.force_authenticate(user=self.employer)

        for i in range(20):
            resp = self.client.post(
                "/api/vacancies/",
                {
                    "company": self.company.id,
                    "category": self.category.id,
                    "title": f"Role #{i}",
                    "description": "Valid description",
                },
            )
            self.assertEqual(resp.status_code, 201)

        blocked = self.client.post(
            "/api/vacancies/",
            {
                "company": self.company.id,
                "category": self.category.id,
                "title": "Role #21",
                "description": "Should be throttled",
            },
        )
        self.assertEqual(blocked.status_code, 429)


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "vacancies-celery-tests",
        }
    },
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    CELERY_TASK_ALWAYS_EAGER=True,
)
class VacancyCeleryTasksTests(APITestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()
        cls.employer = User.objects.create_user(
            username="emp_celery",
            email="emp_celery@test.com",
            password="TestPassword123!",
            role="employer",
        )
        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Async Labs",
            description="Event-driven platform",
            location="Almaty",
            industry="IT",
        )
        cls.category = JobCategory.objects.create(
            name="Distributed Systems",
            description="Async workers and queues",
        )

    def test_publish_and_status_change_tasks_send_idempotent_emails(self) -> None:
        from django.core import mail

        from .models import VacancyNotificationLog
        from .tasks import (
            notify_owner_vacancy_published,
            notify_owner_vacancy_status_changed,
        )

        mail.outbox.clear()
        VacancyNotificationLog.objects.all().delete()

        vacancy = Vacancy.objects.create(
            company=self.company,
            category=self.category,
            title="Celery Worker Engineer",
            description="Build background pipelines",
            is_active=True,
        )

        first = notify_owner_vacancy_published(vacancy.id)
        duplicate = notify_owner_vacancy_published(vacancy.id)
        self.assertEqual(first, "sent")
        self.assertEqual(duplicate, "duplicate")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Your vacancy has been published")

        vacancy.is_active = False
        vacancy.save()
        status_res = notify_owner_vacancy_status_changed(vacancy.id, False)
        self.assertEqual(status_res, "sent")
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[1].subject, "Vacancy deactivated")

    def test_deactivate_expired_vacancies_periodic_task(self) -> None:
        from datetime import timedelta

        from django.core import mail
        from django.utils import timezone

        from .models import VacancyNotificationLog
        from .tasks import deactivate_expired_vacancies

        mail.outbox.clear()
        VacancyNotificationLog.objects.all().delete()

        expired_vacancy = Vacancy.objects.create(
            company=self.company,
            category=self.category,
            title="Expired Role",
            description="Past deadline",
            is_active=True,
            expires_at=timezone.now() - timedelta(hours=2),
        )
        active_vacancy = Vacancy.objects.create(
            company=self.company,
            category=self.category,
            title="Active Future Role",
            description="Still open",
            is_active=True,
            expires_at=timezone.now() + timedelta(days=7),
        )

        deactivated_count = deactivate_expired_vacancies()
        self.assertEqual(deactivated_count, 1)

        expired_vacancy.refresh_from_db()
        active_vacancy.refresh_from_db()
        self.assertFalse(expired_vacancy.is_active)
        self.assertTrue(active_vacancy.is_active)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Your vacancy has expired")