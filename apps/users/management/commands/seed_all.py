from datetime import date, time, timedelta
from decimal import Decimal
from typing import Any

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.applications.models import (
    Application,
    ApplicationNotificationLog,
    ApplicationStatus,
    ApplicationStatusHistory,
    Education,
    Experience,
    Resume,
    ResumeLanguage,
    ResumeSkill,
    ResumeTranslation,
    Skill,
    SkillLevel,
)
from apps.companies.models import (
    Company,
    CompanyNotificationLog,
    CompanyTranslation,
    CompanyVerification,
    Review,
)
from apps.interviews.models import Interview, InterviewFeedBack
from apps.users.models import JobSeekerProfile, Language, Role
from apps.vacancies.models import (
    JobCategory,
    JobCategoryTranslation,
    Vacancy,
    VacancyNotificationLog,
    VacancyTranslation,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed database with initial demo data across all JumysTap modules."

    @transaction.atomic
    def handle(self, *args: Any, **options: Any) -> None:
        self.stdout.write("Seeding JumysTap database...")

        # 1. Users & Profiles
        admin_user, _ = User.objects.get_or_create(
            username="admin_jumystap",
            defaults={
                "email": "admin@jumystap.kz",
                "role": Role.EMPLOYER,
                "preferred_language": Language.ENGLISH,
                "first_name": "System",
                "last_name": "Admin",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.set_password("Password123!")
        admin_user.save(update_fields=["password"])

        employer1, _ = User.objects.get_or_create(
            username="hr_kaspi",
            defaults={
                "email": "hr@kaspilab.kz",
                "role": Role.EMPLOYER,
                "preferred_language": Language.RUSSIAN,
                "first_name": "Amina",
                "last_name": "Suleimenova",
            },
        )
        employer1.set_password("Password123!")
        employer1.save(update_fields=["password"])

        employer2, _ = User.objects.get_or_create(
            username="hr_kolesa",
            defaults={
                "email": "talent@kolesa-demo.kz",
                "role": Role.EMPLOYER,
                "preferred_language": Language.KAZAKH,
                "first_name": "Daniyar",
                "last_name": "Bekov",
            },
        )
        employer2.set_password("Password123!")
        employer2.save(update_fields=["password"])

        seeker1, _ = User.objects.get_or_create(
            username="zhumabek_dev",
            defaults={
                "email": "zhumabek@student.kbtu.kz",
                "role": Role.JOB_SEEKER,
                "preferred_language": Language.ENGLISH,
                "first_name": "Zhumabek",
                "last_name": "Askerbekuly",
            },
        )
        seeker1.set_password("Password123!")
        seeker1.save(update_fields=["password"])

        seeker2, _ = User.objects.get_or_create(
            username="aigerim_qa",
            defaults={
                "email": "aigerim@student.kbtu.kz",
                "role": Role.JOB_SEEKER,
                "preferred_language": Language.RUSSIAN,
                "first_name": "Aigerim",
                "last_name": "Nurlanova",
            },
        )
        seeker2.set_password("Password123!")
        seeker2.save(update_fields=["password"])

        JobSeekerProfile.objects.get_or_create(
            user=seeker1,
            defaults={
                "phone": "+77011112233",
                "location": "Almaty, Kazakhstan",
                "bio": "Backend developer specializing in Python, Django, DRF, and PostgreSQL.",
            },
        )
        JobSeekerProfile.objects.get_or_create(
            user=seeker2,
            defaults={
                "phone": "+77024445566",
                "location": "Astana, Kazakhstan",
                "bio": "QA & Automation engineer focused on API testing and CI pipelines.",
            },
        )

        # 2. Companies, Translations, Verifications & Reviews
        company1, _ = Company.objects.get_or_create(
            name="Kaspi Tech Lab",
            owner=employer1,
            defaults={
                "description": "FinTech and e-commerce engineering hub in Almaty.",
                "location": "Almaty, Kazakhstan",
                "industry": "FinTech",
            },
        )
        CompanyTranslation.objects.get_or_create(
            company=company1,
            language="ru",
            defaults={
                "name": "Kaspi Tech Lab",
                "description": "Инженерный центр финтеха и электронной коммерции в Алматы.",
            },
        )
        CompanyTranslation.objects.get_or_create(
            company=company1,
            language="kk",
            defaults={
                "name": "Kaspi Tech Lab",
                "description": "Алматыдағы финтех және электрондық коммерция инженерлік орталығы.",
            },
        )
        CompanyVerification.objects.get_or_create(
            company=company1,
            defaults={"status": "approved"},
        )

        company2, _ = Company.objects.get_or_create(
            name="Kolesa Engineering",
            owner=employer2,
            defaults={
                "description": "High-load classifieds and product development company.",
                "location": "Almaty, Kazakhstan",
                "industry": "IT & Digital",
            },
        )
        CompanyTranslation.objects.get_or_create(
            company=company2,
            language="ru",
            defaults={
                "name": "Kolesa Engineering",
                "description": "Продуктовая IT-компания, создающая высоконагруженные сервисы.",
            },
        )
        CompanyVerification.objects.get_or_create(
            company=company2,
            defaults={"status": "approved"},
        )

        Review.objects.get_or_create(
            company=company1,
            user=seeker1,
            defaults={
                "rating": 5,
                "comment": "Strong engineering culture and transparent technical interviews.",
            },
        )
        CompanyNotificationLog.objects.get_or_create(
            event_key="seed:company:verified:kaspi",
            defaults={"recipient": employer1.email},
        )

        # 3. Job Categories & Vacancies
        cat_backend, _ = JobCategory.objects.get_or_create(
            name="Backend Development",
            defaults={
                "description": "Server-side APIs, databases, caching, and distributed workers.",
            },
        )
        JobCategoryTranslation.objects.get_or_create(
            category=cat_backend,
            language="ru",
            defaults={
                "name": "Backend-разработка",
                "description": "Серверные API, базы данных, кэширование и фоновые воркеры.",
            },
        )
        JobCategoryTranslation.objects.get_or_create(
            category=cat_backend,
            language="kk",
            defaults={
                "name": "Backend-әзірлеу",
                "description": "Серверлік API, дерекқорлар және фондық тапсырмалар.",
            },
        )

        cat_qa, _ = JobCategory.objects.get_or_create(
            name="Quality Assurance",
            defaults={
                "description": "Manual and automated testing of web and mobile platforms.",
            },
        )
        JobCategoryTranslation.objects.get_or_create(
            category=cat_qa,
            language="ru",
            defaults={
                "name": "Тестирование (QA)",
                "description": "Ручное и автоматизированное тестирование сервисов.",
            },
        )

        employment_choices = [
            c[0] for c in Vacancy._meta.get_field("employment_type").choices
        ] or ["full_time"]
        work_choices = [
            c[0] for c in Vacancy._meta.get_field("work_type").choices
        ] or ["hybrid"]

        vac1, _ = Vacancy.objects.get_or_create(
            company=company1,
            title="Middle Python / Django Developer",
            defaults={
                "category": cat_backend,
                "description": "Design and scale REST APIs for financial services.",
                "requirements": "Python 3.12, Django, DRF, PostgreSQL, Redis, Celery.",
                "employment_type": employment_choices[0],
                "work_type": work_choices[0],
                "location": "Almaty, Kazakhstan",
                "salary_min": Decimal("700000.00"),
                "salary_max": Decimal("1100000.00"),
                "is_active": True,
                "expires_at": timezone.now() + timedelta(days=30),
            },
        )
        VacancyTranslation.objects.get_or_create(
            vacancy=vac1,
            language="ru",
            defaults={
                "title": "Middle Python / Django разработчик",
                "description": "Проектирование и масштабирование REST API для финтех-сервисов.",
                "requirements": "Python 3.12, Django, DRF, PostgreSQL, Redis, Celery.",
            },
        )
        VacancyTranslation.objects.get_or_create(
            vacancy=vac1,
            language="kk",
            defaults={
                "title": "Middle Python / Django әзірлеушісі",
                "description": "Қаржы сервистеріне арналған REST API жобалау және дамыту.",
                "requirements": "Python 3.12, Django, DRF, PostgreSQL, Redis, Celery.",
            },
        )

        vac2, _ = Vacancy.objects.get_or_create(
            company=company2,
            title="QA Automation Engineer (Python)",
            defaults={
                "category": cat_qa,
                "description": "Build automated API and regression test suites.",
                "requirements": "Pytest, REST API testing, Docker, CI/CD.",
                "employment_type": employment_choices[0],
                "work_type": work_choices[-1],
                "location": "Almaty / Remote",
                "salary_min": Decimal("550000.00"),
                "salary_max": Decimal("850000.00"),
                "is_active": True,
                "expires_at": timezone.now() + timedelta(days=25),
            },
        )
        VacancyTranslation.objects.get_or_create(
            vacancy=vac2,
            language="ru",
            defaults={
                "title": "Инженер по автоматизации тестирования (Python)",
                "description": "Разработка автотестов для API и регрессионного тестирования.",
                "requirements": "Pytest, тестирование REST API, Docker, CI/CD.",
            },
        )
        VacancyNotificationLog.objects.get_or_create(
            event_key="seed:vacancy:published:1",
            defaults={"recipient": employer1.email},
        )

        # 4. Resumes, Skills & Applications
        resume1, _ = Resume.objects.get_or_create(
            user=seeker1,
            title="Backend Python / Django Developer",
            defaults={
                "summary": "Backend engineer experienced in Django REST Framework, PostgreSQL, Redis, and Celery.",
                "is_default": True,
            },
        )
        ResumeTranslation.objects.get_or_create(
            resume=resume1,
            language=ResumeLanguage.RU,
            defaults={
                "title": "Backend Python / Django разработчик",
                "summary": "Backend-разработчик с опытом работы с Django REST Framework, PostgreSQL, Redis и Celery.",
            },
        )
        ResumeTranslation.objects.get_or_create(
            resume=resume1,
            language=ResumeLanguage.KK,
            defaults={
                "title": "Backend Python / Django әзірлеушісі",
                "summary": "Django REST Framework, PostgreSQL, Redis және Celery тәжірибесі бар әзірлеуші.",
            },
        )

        Education.objects.get_or_create(
            resume=resume1,
            institution="Kazakh-British Technical University (KBTU)",
            degree="Bachelor of Science",
            defaults={
                "field_of_study": "Information Systems",
                "start_date": date(2023, 9, 1),
                "end_date": date(2027, 6, 1),
                "description": "Coursework in Software Engineering, DBMS, and Distributed Systems.",
            },
        )
        Experience.objects.get_or_create(
            resume=resume1,
            company_name="Alatau Digital",
            position="Junior Backend Developer",
            defaults={
                "start_date": date(2025, 6, 1),
                "end_date": date(2026, 8, 31),
                "description": "Implemented REST APIs, Redis caching, and asynchronous Celery tasks.",
            },
        )

        skill_python, _ = Skill.objects.get_or_create(name="Python")
        skill_django, _ = Skill.objects.get_or_create(name="Django REST Framework")
        skill_postgres, _ = Skill.objects.get_or_create(name="PostgreSQL")

        ResumeSkill.objects.get_or_create(
            resume=resume1,
            skill=skill_python,
            defaults={"level": SkillLevel.ADVANCED},
        )
        ResumeSkill.objects.get_or_create(
            resume=resume1,
            skill=skill_django,
            defaults={"level": SkillLevel.ADVANCED},
        )
        ResumeSkill.objects.get_or_create(
            resume=resume1,
            skill=skill_postgres,
            defaults={"level": SkillLevel.INTERMEDIATE},
        )

        app1, _ = Application.objects.get_or_create(
            user=seeker1,
            vacancy=vac1,
            defaults={
                "resume": resume1,
                "status": ApplicationStatus.INTERVIEW,
                "cover_letter": "I would love to join Kaspi Tech Lab as a Python/Django backend developer.",
            },
        )
        ApplicationStatusHistory.objects.get_or_create(
            application=app1,
            status=ApplicationStatus.INTERVIEW,
            changed_by=employer1,
            defaults={
                "comment": "Resume approved; moved to technical interview stage.",
            },
        )
        ApplicationNotificationLog.objects.get_or_create(
            event_key="seed:application:created:1",
            defaults={"recipient": employer1.email},
        )

        # 5. Interviews & Feedback
        interview1, _ = Interview.objects.get_or_create(
            application=app1,
            defaults={
                "date": timezone.localdate() + timedelta(days=2),
                "start_time": time(15, 0),
                "end_time": time(16, 0),
                "type": Interview.Type.ONLINE,
                "meeting_link": "https://meet.google.com/jumystap-backend-interview",
                "status": Interview.Status.SCHEDULED,
            },
        )
        InterviewFeedBack.objects.get_or_create(
            interview=interview1,
            defaults={
                "rating": 5,
                "notes": "Strong understanding of ORM query optimization, DRF serializers, and Redis.",
                "recommendation": InterviewFeedBack.Recommendation.HIRE,
                "created_by": employer1,
            },
        )

        self.stdout.write(self.style.SUCCESS("Database seeded successfully!"))