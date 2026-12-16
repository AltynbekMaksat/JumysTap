from settings.language import UserLanguageMixin
from django.utils.translation import gettext_lazy as _
from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import JobSeekerProfile, User
from .permissions import IsJobSeeker, IsOwnerOrAdmin
from .serializers import (
    JobSeekerProfileSerializer,
    RegisterSerializer,
    UserSerializer,
    UserReadSerializer,
    JobSeekerProfileReadSerializer,
)


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class UserMeView(UserLanguageMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated, IsOwnerOrAdmin]

    def get_serializer_class(self):
        return UserReadSerializer if self.request.method in ("GET", "HEAD") else UserSerializer

    def get_object(self) -> User:
        self.check_object_permissions(self.request, self.request.user)
        return self.request.user


class JobSeekerProfileView(UserLanguageMixin, generics.GenericAPIView):
    serializer_class = JobSeekerProfileSerializer
    permission_classes = [
        IsAuthenticated,
        IsJobSeeker,
        IsOwnerOrAdmin,
    ]

    def get_serializer_class(self):
        return JobSeekerProfileReadSerializer if self.request.method in ("GET", "HEAD") else JobSeekerProfileSerializer

    def get_profile(self) -> JobSeekerProfile:
        try:
            profile = JobSeekerProfile.objects.get(
                user=self.request.user
            )
        except JobSeekerProfile.DoesNotExist as exc:
            raise NotFound(
                _("Job seeker profile does not exist.")
            ) from exc

        self.check_object_permissions(self.request, profile)

        return profile

    def get(self, request) -> Response:
        profile = self.get_profile()
        serializer = self.get_serializer(profile)
        return Response(serializer.data)

    def post(self, request) -> Response:
        if JobSeekerProfile.objects.filter(
            user=request.user
        ).exists():
            return Response(
                {"detail": _("Profile already exists.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=request.user)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )

    def put(self, request) -> Response:
        profile = self.get_profile()
        serializer = self.get_serializer(
            profile,
            data=request.data,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    def patch(self, request) -> Response:
        profile = self.get_profile()
        serializer = self.get_serializer(
            profile,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    def delete(self, request) -> Response:
        profile = self.get_profile()
        profile.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)