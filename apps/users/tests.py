from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import JobSeekerProfile, User
from .permissions import IsOwnerOrAdmin


class UsersAPITests(APITestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="StrongPass2026!",
            role="job_seeker",
        )

    def test_registration(self) -> None:
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "newuser",
                "email": "new@example.com",
                "first_name": "New",
                "last_name": "User",
                "password": "StrongPass2026!",
                "password_confirmation": "StrongPass2026!",
                "role": "job_seeker",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_registration_allows_employer_role(self) -> None:
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "newemployer",
                "email": "employer@example.com",
                "password": "StrongPass2026!",
                "password_confirmation": "StrongPass2026!",
                "role": "employer",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_registration_rejects_invalid_role(self) -> None:
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "invaliduser",
                "email": "invalid@example.com",
                "password": "StrongPass2026!",
                "password_confirmation": "StrongPass2026!",
                "role": "admin",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_registration_rejects_duplicate_email(self) -> None:
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "anotheruser",
                "email": "TEST@EXAMPLE.COM",
                "password": "StrongPass2026!",
                "password_confirmation": "StrongPass2026!",
                "role": "job_seeker",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_login(self) -> None:
        response = self.client.post(
            reverse("users:login"),
            {
                "username": "testuser",
                "password": "StrongPass2026!",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)

    def test_me_requires_authentication(self) -> None:
        response = self.client.get(reverse("users:user_me"))

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_me(self) -> None:
        self.client.force_authenticate(user=self.user)

        response = self.client.get(reverse("users:user_me"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["username"], "testuser")

    def test_update_me(self) -> None:
        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            reverse("users:user_me"),
            {"first_name": "Maksat"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Maksat")

    def test_update_me_rejects_duplicate_email(self) -> None:
        another_user = User.objects.create_user(
            username="anotheruser",
            email="another@example.com",
            password="StrongPass2026!",
            role="job_seeker",
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            reverse("users:user_me"),
            {"email": another_user.email},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_delete_me(self) -> None:
        self.client.force_authenticate(user=self.user)

        response = self.client.delete(reverse("users:user_me"))

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            User.objects.filter(id=self.user.id).exists()
        )

    def test_create_profile(self) -> None:
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse("users:job_seeker_profile"),
            {
                "phone": "+77001234567",
                "location": "Almaty",
                "bio": "Junior Django Developer",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertTrue(
            JobSeekerProfile.objects.filter(user=self.user).exists()
        )

    def test_create_profile_rejects_invalid_phone(self) -> None:
        self.client.force_authenticate(user=self.user)

        response = self.client.post(
            reverse("users:job_seeker_profile"),
            {
                "phone": "invalid-phone",
                "location": "Almaty",
                "bio": "Junior Django Developer",
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_employer_cannot_create_profile(self) -> None:
        employer = User.objects.create_user(
            username="employer",
            email="employer@example.com",
            password="StrongPass2026!",
            role="employer",
        )

        self.client.force_authenticate(user=employer)

        response = self.client.post(
            reverse("users:job_seeker_profile"),
            {"location": "Almaty"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_user_cannot_view_another_users_profile(self) -> None:
        another_user = User.objects.create_user(
            username="anotheruser",
            email="another@example.com",
            password="StrongPass2026!",
            role="job_seeker",
        )
        JobSeekerProfile.objects.create(user=another_user)

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            reverse("users:job_seeker_profile")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_user_cannot_update_another_users_profile(self) -> None:
        another_user = User.objects.create_user(
            username="anotheruser",
            email="another@example.com",
            password="StrongPass2026!",
            role="job_seeker",
        )
        JobSeekerProfile.objects.create(
            user=another_user,
            location="Astana",
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            reverse("users:job_seeker_profile"),
            {"location": "Almaty"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_update_profile_with_put(self) -> None:
        JobSeekerProfile.objects.create(
            user=self.user,
            phone="+77001234567",
            location="Astana",
            bio="Old bio",
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.put(
            reverse("users:job_seeker_profile"),
            {
                "phone": "+77007654321",
                "location": "Almaty",
                "bio": "Updated bio",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["location"], "Almaty")

    def test_delete_profile(self) -> None:
        JobSeekerProfile.objects.create(user=self.user)

        self.client.force_authenticate(user=self.user)

        response = self.client.delete(
            reverse("users:job_seeker_profile")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            JobSeekerProfile.objects.filter(user=self.user).exists()
        )

    def test_get_profile(self) -> None:
        JobSeekerProfile.objects.create(
            user=self.user,
            phone="+77001234567",
            location="Almaty",
            bio="Django Developer",
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            reverse("users:job_seeker_profile")
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["location"], "Almaty")

    def test_update_profile_with_patch(self) -> None:
        JobSeekerProfile.objects.create(
            user=self.user,
            location="Astana",
            bio="Old bio",
        )

        self.client.force_authenticate(user=self.user)

        response = self.client.patch(
            reverse("users:job_seeker_profile"),
            {"location": "Almaty"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        profile = JobSeekerProfile.objects.get(user=self.user)
        self.assertEqual(profile.location, "Almaty")
        self.assertEqual(profile.bio, "Old bio")


class UserPermissionTests(APITestCase):
    def setUp(self) -> None:
        self.user = User.objects.create_user(
            username="permission_user",
            email="permission@example.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        self.other_user = User.objects.create_user(
            username="other_user",
            email="other@example.com",
            password="TestPassword123!",
            role="job_seeker",
        )

        self.admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="AdminPassword123!",
        )

        self.permission = IsOwnerOrAdmin()

    def test_has_permission_authenticated_user(self) -> None:
        request = SimpleNamespace(user=self.user)

        self.assertTrue(
            self.permission.has_permission(request, None)
        )

    def test_has_permission_anonymous_user(self) -> None:
        request = SimpleNamespace(user=AnonymousUser())

        self.assertFalse(
            self.permission.has_permission(request, None)
        )

    def test_owner_can_access_own_profile(self) -> None:
        profile = JobSeekerProfile.objects.create(
            user=self.user,
        )
        request = SimpleNamespace(user=self.user)

        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                profile,
            )
        )

    def test_user_cannot_access_another_users_profile(self) -> None:
        profile = JobSeekerProfile.objects.create(
            user=self.other_user,
        )
        request = SimpleNamespace(user=self.user)

        self.assertFalse(
            self.permission.has_object_permission(
                request,
                None,
                profile,
            )
        )

    def test_admin_can_access_another_users_profile(self) -> None:
        profile = JobSeekerProfile.objects.create(
            user=self.other_user,
        )
        request = SimpleNamespace(user=self.admin)

        self.assertTrue(
            self.permission.has_object_permission(
                request,
                None,
                profile,
            )
        )

