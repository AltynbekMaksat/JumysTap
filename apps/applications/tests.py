from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.companies.models import Company
from apps.vacancies.models import JobCategory, Vacancy

from .models import Application, ApplicationStatusHistory, Resume


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "resumes-crud-tests",
        }
    }
)
class ResumeCRUDTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()

        cls.job_seeker = User.objects.create_user(
            username="seeker_resume",
            email="seeker_resume@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        cls.resume = Resume.objects.create(
            user=cls.job_seeker,
            title="Python Developer CV",
            summary="Junior backend developer",
        )

    def test_resume_create(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.post(
            "/api/resumes/",
            {
                "title": "Django Developer CV",
                "summary": "REST API, PostgreSQL",
            },
        )

        self.assertEqual(response.status_code, 201)

        resume = Resume.objects.get(title="Django Developer CV")
        self.assertEqual(resume.user, self.job_seeker)

    def test_resume_list(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.get("/api/resumes/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    def test_resume_detail(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.get(f"/api/resumes/{self.resume.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["title"], "Python Developer CV")

    def test_resume_update(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.patch(
            f"/api/resumes/{self.resume.id}/",
            {"title": "Updated CV"},
        )

        self.assertEqual(response.status_code, 200)

        self.resume.refresh_from_db()
        self.assertEqual(self.resume.title, "Updated CV")

    def test_resume_delete(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.delete(f"/api/resumes/{self.resume.id}/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Resume.objects.filter(id=self.resume.id).exists())


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "applications-crud-tests",
        }
    }
)
class ApplicationCRUDTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()

        cls.employer = User.objects.create_user(
            username="employer_app",
            email="employer_app@test.com",
            password="TestPassword123!",
            role="employer",
        )

        cls.job_seeker = User.objects.create_user(
            username="seeker_app",
            email="seeker_app@test.com",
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

        cls.category = JobCategory.objects.create(
            name="Backend Development",
            description="Server-side engineering",
        )

        cls.vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Python Django Developer",
            description="Build REST APIs",
            is_active=True,
        )

        cls.other_vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Go Developer",
            description="High-load services",
            is_active=True,
        )

        cls.resume = Resume.objects.create(
            user=cls.job_seeker,
            title="Python Developer CV",
        )

        cls.application = Application.objects.create(
            user=cls.job_seeker,
            vacancy=cls.vacancy,
            resume=cls.resume,
            cover_letter="Hello!",
        )

    def test_application_create(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.post(
            "/api/applications/",
            {
                "vacancy": self.other_vacancy.id,
                "resume": self.resume.id,
                "cover_letter": "I want this job",
            },
        )

        self.assertEqual(response.status_code, 201)

        application = Application.objects.get(
            user=self.job_seeker,
            vacancy=self.other_vacancy,
        )
        self.assertEqual(application.status, "applied")

    def test_application_list(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.get("/api/applications/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)

    def test_application_detail(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.get(f"/api/applications/{self.application.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["cover_letter"], "Hello!")

    def test_application_update(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.patch(
            f"/api/applications/{self.application.id}/",
            {"cover_letter": "Updated letter"},
        )

        self.assertEqual(response.status_code, 200)

        self.application.refresh_from_db()
        self.assertEqual(self.application.cover_letter, "Updated letter")

    def test_application_delete(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        url = f"/api/applications/{self.application.id}/"
        response = self.client.delete(url)

        self.assertEqual(response.status_code, 204)
        self.assertFalse(
            Application.objects.filter(id=self.application.id).exists()
        )


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "applications-status-tests",
        }
    }
)
class ApplicationStatusTransitionTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()

        cls.employer = User.objects.create_user(
            username="employer_status",
            email="employer_status@test.com",
            password="TestPassword123!",
            role="employer",
        )

        cls.job_seeker = User.objects.create_user(
            username="seeker_status",
            email="seeker_status@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Status Company",
            description="Company for testing.",
            location="Almaty",
            industry="IT",
        )

        cls.category = JobCategory.objects.create(name="Status Category")

        cls.vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Python Developer",
            description="Build REST APIs",
            is_active=True,
        )

        cls.resume = Resume.objects.create(
            user=cls.job_seeker,
            title="Python Developer CV",
        )

        cls.application = Application.objects.create(
            user=cls.job_seeker,
            vacancy=cls.vacancy,
            resume=cls.resume,
        )

    def test_applied_to_viewed(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "viewed", "comment": "Looked at the resume"},
        )

        self.assertEqual(response.status_code, 200)

        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "viewed")

    def test_status_change_creates_history(self) -> None:
        self.client.force_authenticate(user=self.employer)

        self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "viewed"},
        )

        self.assertTrue(
            ApplicationStatusHistory.objects.filter(
                application=self.application,
                status="viewed",
                changed_by=self.employer,
            ).exists()
        )

    def test_full_way_to_accepted(self) -> None:
        self.client.force_authenticate(user=self.employer)

        for new_status in ("viewed", "interview", "accepted"):
            response = self.client.post(
                f"/api/applications/{self.application.id}/status/",
                {"status": new_status},
            )
            self.assertEqual(response.status_code, 200)

        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "accepted")

    def test_cannot_skip_status(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "accepted"},
        )

        self.assertEqual(response.status_code, 400)

        self.application.refresh_from_db()
        self.assertEqual(self.application.status, "applied")

    def test_cannot_set_same_status(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "applied"},
        )

        self.assertEqual(response.status_code, 400)

    def test_cannot_change_final_status(self) -> None:
        self.application.status = "rejected"
        self.application.save()

        self.client.force_authenticate(user=self.employer)

        response = self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "viewed"},
        )

        self.assertEqual(response.status_code, 400)

    def test_status_history_list(self) -> None:
        self.client.force_authenticate(user=self.employer)

        self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "viewed"},
        )

        response = self.client.get(
            f"/api/applications/{self.application.id}/history/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["status"], "viewed")


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "applications-permission-tests",
        }
    }
)
class ApplicationPermissionTests(APITestCase):
    def setUp(self):
        super().setUp()
        cache.clear()

    @classmethod
    def setUpTestData(cls) -> None:
        User = get_user_model()

        cls.employer = User.objects.create_user(
            username="employer_perm",
            email="employer_perm@test.com",
            password="TestPassword123!",
            role="employer",
        )

        cls.other_employer = User.objects.create_user(
            username="other_employer_perm",
            email="other_employer_perm@test.com",
            password="TestPassword123!",
            role="employer",
        )

        cls.job_seeker = User.objects.create_user(
            username="seeker_perm",
            email="seeker_perm@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        cls.other_seeker = User.objects.create_user(
            username="other_seeker_perm",
            email="other_seeker_perm@test.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        cls.company = Company.objects.create(
            owner=cls.employer,
            name="Perm Company",
            description="Company for testing.",
            location="Almaty",
            industry="IT",
        )

        cls.category = JobCategory.objects.create(name="Perm Category")

        cls.vacancy = Vacancy.objects.create(
            company=cls.company,
            category=cls.category,
            title="Python Developer",
            description="Build REST APIs",
            is_active=True,
        )

        cls.resume = Resume.objects.create(
            user=cls.job_seeker,
            title="Python Developer CV",
        )

        cls.other_resume = Resume.objects.create(
            user=cls.other_seeker,
            title="Other CV",
        )

        cls.application = Application.objects.create(
            user=cls.job_seeker,
            vacancy=cls.vacancy,
            resume=cls.resume,
        )

    def test_anonymous_cannot_see_applications(self) -> None:
        response = self.client.get("/api/applications/")

        self.assertEqual(response.status_code, 401)

    def test_anonymous_cannot_see_resumes(self) -> None:
        response = self.client.get("/api/resumes/")

        self.assertEqual(response.status_code, 401)

    def test_employer_cannot_apply(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.post(
            "/api/applications/",
            {"vacancy": self.vacancy.id, "resume": self.resume.id},
        )

        self.assertEqual(response.status_code, 403)

    def test_cannot_apply_with_other_resume(self) -> None:
        self.client.force_authenticate(user=self.other_seeker)

        response = self.client.post(
            "/api/applications/",
            {"vacancy": self.vacancy.id, "resume": self.resume.id},
        )

        self.assertEqual(response.status_code, 400)

    def test_other_seeker_cannot_see_application(self) -> None:
        self.client.force_authenticate(user=self.other_seeker)

        response = self.client.get(f"/api/applications/{self.application.id}/")

        self.assertEqual(response.status_code, 404)

    def test_seeker_cannot_edit_after_viewed(self) -> None:
        self.application.status = "viewed"
        self.application.save()

        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.patch(
            f"/api/applications/{self.application.id}/",
            {"cover_letter": "New text"},
        )

        self.assertEqual(response.status_code, 403)

    def test_seeker_cannot_delete_after_interview(self) -> None:
        self.application.status = "interview"
        self.application.save()

        self.client.force_authenticate(user=self.job_seeker)

        url = f"/api/applications/{self.application.id}/"
        response = self.client.delete(url)

        self.assertEqual(response.status_code, 403)
        self.assertTrue(
            Application.objects.filter(id=self.application.id).exists()
        )

    def test_seeker_cannot_change_status(self) -> None:
        self.client.force_authenticate(user=self.job_seeker)

        response = self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "viewed"},
        )

        self.assertEqual(response.status_code, 403)

    def test_employer_sees_application_to_own_vacancy(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.get(f"/api/applications/{self.application.id}/")

        self.assertEqual(response.status_code, 200)

    def test_other_employer_cannot_see_application(self) -> None:
        self.client.force_authenticate(user=self.other_employer)

        response = self.client.get(f"/api/applications/{self.application.id}/")

        self.assertEqual(response.status_code, 404)

    def test_other_employer_cannot_change_status(self) -> None:
        self.client.force_authenticate(user=self.other_employer)

        response = self.client.post(
            f"/api/applications/{self.application.id}/status/",
            {"status": "viewed"},
        )

        self.assertEqual(response.status_code, 404)

    def test_employer_cannot_edit_application(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.patch(
            f"/api/applications/{self.application.id}/",
            {"cover_letter": "Changed by employer"},
        )

        self.assertEqual(response.status_code, 403)

    def test_employer_cannot_create_resume(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.post("/api/resumes/", {"title": "Employer CV"})

        self.assertEqual(response.status_code, 403)

    def test_employer_sees_resume_of_applicant(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.get(f"/api/resumes/{self.resume.id}/")

        self.assertEqual(response.status_code, 200)

    def test_employer_cannot_delete_resume(self) -> None:
        self.client.force_authenticate(user=self.employer)

        response = self.client.delete(f"/api/resumes/{self.resume.id}/")

        self.assertEqual(response.status_code, 403)
        self.assertTrue(Resume.objects.filter(id=self.resume.id).exists())

    def test_other_seeker_cannot_see_resume(self) -> None:
        self.client.force_authenticate(user=self.other_seeker)

        response = self.client.get(f"/api/resumes/{self.resume.id}/")

        self.assertEqual(response.status_code, 404)

    def test_other_seeker_cannot_update_resume(self) -> None:
        self.client.force_authenticate(user=self.other_seeker)

        response = self.client.patch(
            f"/api/resumes/{self.resume.id}/",
            {"title": "Hacked"},
        )

        self.assertEqual(response.status_code, 404)

        self.resume.refresh_from_db()
        self.assertEqual(self.resume.title, "Python Developer CV")

    def test_cannot_add_education_to_other_resume(self) -> None:
        self.client.force_authenticate(user=self.other_seeker)

        response = self.client.post(
            "/api/educations/",
            {
                "resume": self.resume.id,
                "institution": "KBTU",
                "degree": "Bachelor",
                "field_of_study": "Computer Science",
                "start_date": "2020-09-01",
            },
        )

        self.assertEqual(response.status_code, 400)
