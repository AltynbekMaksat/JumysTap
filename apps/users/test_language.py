from django.core.cache import cache
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User


class UserLanguageAPITests(APITestCase):
    def setUp(self):
        cache.clear()

        self.password = "StrongPass2026!"

    def create_user(self, username, language):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password=self.password,
            role="job_seeker",
            preferred_language=language,
        )

    def get_access_token(self, username):
        response = self.client.post(
            reverse("users:login"),
            {
                "username": username,
                "password": self.password,
            },
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        return response.data["access"]

    def authenticate_user(self, username):
        token = self.get_access_token(username)

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token}"
        )

    def test_english_language(self):
        self.create_user("english_user", "en")
        self.authenticate_user("english_user")

        response = self.client.get(
            reverse("users:job_seeker_profile")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            str(response.data["detail"]),
            "Job seeker profile does not exist.",
        )

    def test_russian_language(self):
        self.create_user("russian_user", "ru")
        self.authenticate_user("russian_user")

        response = self.client.get(
            reverse("users:job_seeker_profile")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            str(response.data["detail"]),
            "Профиль соискателя не существует.",
        )

    def test_kazakh_language(self):
        self.create_user("kazakh_user", "kk")
        self.authenticate_user("kazakh_user")

        response = self.client.get(
            reverse("users:job_seeker_profile")
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            str(response.data["detail"]),
            "Жұмыс іздеушінің профилі жоқ.",
        )

    def test_language_cache_invalidated_after_update(self):
        user = self.create_user("language_user", "en")

        cache.set(
            f"user_language:{user.pk}",
            "en",
            timeout=300,
        )

        self.authenticate_user("language_user")

        response = self.client.patch(
            reverse("users:user_me"),
            {"preferred_language": "ru"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertIsNone(
            cache.get(f"user_language:{user.pk}")
        )

        response = self.client.get(
            reverse("users:job_seeker_profile")
        )

        self.assertEqual(
            str(response.data["detail"]),
            "Профиль соискателя не существует.",
        )