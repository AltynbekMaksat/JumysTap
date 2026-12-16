# JumysTap — Job Board & Recruitment REST API

**JumysTap** is a full-featured recruitment and job-matching backend platform built with **Django**, **Django REST Framework**, **PostgreSQL**, **Redis**, and **Celery**. The platform connects job seekers and employers with multilingual content support (`en`, `ru`, `kk`), role-based access control, asynchronous background notifications, and automated periodic workflows.

---

## Key Features

- **Custom User & Role Management (`apps.users`):** Custom `User` model with username authentication, JWT tokens (`SimpleJWT`), user roles (`job_seeker`, `employer`), preferred language persistence, and `JobSeekerProfile`.
- **Company Profiles & Verification (`apps.companies`):** Company management, verification workflow (`pending`, `approved`, `rejected`), ratings & reviews with uniqueness constraints, and multilingual translations.
- **Vacancies & Job Categories (`apps.vacancies`):** Advanced filtering (category, company, employment/work type, salary range, active status), search, ordering, custom pagination, Redis cache invalidation, and rate limiting.
- **Resumes & Applications (`apps.applications`):** Structured resumes (`Education`, `Experience`, `Skill`, `ResumeSkill`), state-machine validated application status transitions (`applied` -> `viewed` -> `interview` -> `accepted`/`rejected`), and full status audit history.
- **Interview Scheduling (`apps.interviews`):** Online/offline/phone interview scheduling with time-range validation, automated reminders via Celery Beat, and structured interviewer feedback.
- **Localization (`en` / `ru` / `kk`):** Dynamic response translation via `Accept-Language` header, query parameter `?lang=`, or authenticated user `preferred_language`.

---

## Tech Stack

- **Backend:** Python 3.12, Django 5.1+, Django REST Framework 3.16
- **Database:** PostgreSQL
- **Cache & Rate Limiting:** Redis
- **Async & Periodic Tasks:** Celery 5.6 + Celery Beat
- **Authentication:** `djangorestframework-simplejwt`
- **Admin UI:** `django-unfold` / Django Admin

---

## Project Structure

```text
JumysTap/
├── apps/
│   ├── users/          # Custom User, JWT auth, profiles, seed_all command
│   ├── companies/      # Companies, verification, reviews, translations
│   ├── vacancies/      # Job categories, vacancies, Redis caching, rate limits
│   ├── applications/   # Resumes, skills, applications, status history
│   └── interviews/     # Interviews, reminders, interview feedback
├── base/               # Shared pagination, serializer mixins, cache utilities and translations
├── docs/               # Database ER diagram (er_diagram.png)
├── locale/             # Gettext catalogs (ru, kk; English source strings)
├── requirements/       # Environment dependencies
└── settings/           # Modular Django settings, URLs, Celery config



```

---

## Setup & Installation

### 1. Clone and create virtual environment
```bash
git clone https://github.com/AltynbekMaksat/JumysTap.git
cd JumysTap
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements/base.txt
```

### 3. Configure environment variables
Create a `.env` file in the project root with your database, secret key, and Redis settings:
```env
DJANGO_SECRET_KEY=your-secret-key
DB_NAME=jumystap
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
REDIS_URL=redis://localhost:6379/1
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

### 4. Apply migrations and seed initial data
```bash
python manage.py migrate
python manage.py seed_all
```

*(Demo credentials created by `seed_all` use password `Password123!`, e.g., `admin_jumystap`, `hr_kaspi`, `zhumabek_dev`.)*

### 5. Run server and Celery workers
```bash
python manage.py runserver
celery -A settings worker -l info
celery -A settings beat -l info
```

---

## API Endpoints Overview

| Module | Base Prefix | Key Endpoints |
| :--- | :--- | :--- |
| **Users & Auth** | `/api/users/` | `register/`, `login/`, `token/refresh/`, `me/`, `profile/` |
| **Companies** | `/api/companies/` | `/`, `/{id}/`, `/{id}/reviews/` (verification is managed in Django Admin) |
| **Vacancies** | `/api/vacancies/` | `/`, `/{id}/`, `categories/`, `categories/{id}/` |
| **Resumes** | `/api/resumes/` | `/`, `/{id}/`, `educations/`, `experiences/`, `skills/` |
| **Applications** | `/api/applications/` | `/`, `/{id}/`, `/{id}/status/`, `/{id}/history/` |
| **Interviews** | `/api/interviews/` | `interviews/`, `interviews/{id}/`, `interviews/{id}/confirm/`, `interview-feedbacks/` |

---

## Database ER Diagram

![Database ER Diagram](docs/er_diagram.png)

---

## Team

- **Altynbek Maksat** — Team Lead, Users & Authentication, Celery Beat
- **Zhumabek Askerbekuly** — Vacancies & Categories, Pagination, Seeding & Documentation
- **Dauirkhankyzy Balnur** — Companies, Verification & Reviews
- **Aigerim** — Resumes, Applications & Status Workflow
- **Ayala Nurakyn** — Interviews & Feedback

## Localization

System messages are translated using Django gettext. English is the source language;
Russian and Kazakh catalogs are stored in `locale/`. Content translations remain in
existing database models. The language priority is `?lang=`, `Accept-Language`,
user preference, then English. Redis caches the user preference. Celery tasks select
the recipient's language explicitly. To update catalogs (GNU gettext is required):

```bash
python manage.py makemessages -l ru -l kk
python manage.py compilemessages
```

## Verification

Start PostgreSQL and Redis before running the following commands. Run seeds only on a
dedicated demo database, never on a public production deployment.

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py seed_all
python manage.py test
```

Use the `X-Cache` header to inspect HIT/MISS on cached API endpoints. See
`docs/er_diagram.png` for the project models and relationships.
