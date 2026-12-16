from settings.language import UserLanguageMixin
from typing import ClassVar, Any, Callable

from django.db import IntegrityError, transaction
from django.db.models import QuerySet
from django.utils.translation import gettext as _
from rest_framework.exceptions import ValidationError
from rest_framework import filters

from django.conf import settings
from django.shortcuts import get_object_or_404

from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.request import Request
from rest_framework.serializers import BaseSerializer

from settings.rate_limit import rate_limit
from base.cache import access_scope, cached_response, get_version

from .cache_utils import get_cache_version, make_cache_key
from .language import get_requested_language
from .models import Company, Review
from .permissions import (
    IsCompanyOwnerOrReadOnly,
    IsEmployerOrReadOnly,
    IsReviewAuthorOrReadOnly,
)
from .serializers import CompanyReadSerializer, CompanyWriteSerializer, ReviewReadSerializer, ReviewWriteSerializer


class CompanyCacheMixin:
    def cache_response(self, request: Request, key: str, timeout: int, callback: Callable[[Request], Response]) -> Response:
        return cached_response(key, timeout, lambda: callback(request))

    def request_cache_parts(self, request: Request) -> tuple[str, object, str]:
        user = request.user
        user_id = access_scope(user)

        return (
            get_requested_language(request),
            user_id,
            request.build_absolute_uri(),
        )


class CompanyViewSet(UserLanguageMixin, CompanyCacheMixin, viewsets.ModelViewSet):
    queryset = Company.objects.select_related("owner").all()
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "industry", "location"]
    ordering_fields = ["name", "created_at"]
    serializer_class = CompanyReadSerializer
    permission_classes: ClassVar[list] = [
        IsEmployerOrReadOnly,
        IsCompanyOwnerOrReadOnly,
    ]

    def get_serializer_class(self) -> type[BaseSerializer]:
        if self.action in ("list", "retrieve"):
            return CompanyReadSerializer
        return CompanyWriteSerializer

    def get_queryset(self) -> QuerySet[Company]:
        queryset = super().get_queryset()

        if self.action in ("list", "retrieve"):
            for field in ("industry", "location"):
                value = self.request.query_params.get(field)
                if value:
                    queryset = queryset.filter(**{f"{field}__iexact": value})
            return queryset.prefetch_related("translations")
        return queryset

    def perform_create(self, serializer: BaseSerializer) -> None:
        serializer.save(owner=self.request.user)

    @rate_limit(limit=100, period=3600, scope="companies-list")
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        version = get_version("companies:list:version")

        key = make_cache_key(
            "company-list",
            version,
            *self.request_cache_parts(request),
        )

        return self.cache_response(
            request,
            key,
            settings.COMPANY_CACHE_TIMEOUT,
            lambda req: super(CompanyViewSet, self).list(req, *args, **kwargs),
        )

    @rate_limit(limit=100, period=3600, scope="companies-detail")
    def retrieve(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        company_id = self.kwargs["pk"]
        version = get_cache_version(company_id)

        key = make_cache_key(
            "company_detail",
            company_id,
            version,
            *self.request_cache_parts(request),
        )

        return self.cache_response(
            request,
            key,
            settings.COMPANY_CACHE_TIMEOUT,
            lambda req: super(CompanyViewSet, self).retrieve(req, *args, **kwargs),
        )

    @rate_limit(limit=30, period=3600, scope="companies-create")
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="companies-update")
    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="companies-delete")
    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().destroy(request, *args, **kwargs)


class CompanyReviewListCreateView(UserLanguageMixin, CompanyCacheMixin, generics.ListCreateAPIView):
    serializer_class = ReviewReadSerializer
    permission_classes: ClassVar[list] = [IsAuthenticatedOrReadOnly]

    def get_serializer_class(self) -> type[BaseSerializer]:
        if self.request.method == "GET":
            return ReviewReadSerializer
        return ReviewWriteSerializer

    def get_company(self) -> Company:
        return get_object_or_404(
            Company,
            pk=self.kwargs["company_id"],
        )

    def get_queryset(self) -> QuerySet[Review]:
        return Review.objects.filter(
            company=self.get_company(),
        ).select_related("user", "company")

    def perform_create(self, serializer: BaseSerializer) -> None:
        company = self.get_company()
        user = self.request.user
        if Review.objects.filter(company=company, user=user).exists():
            raise ValidationError(_("You have already reviewed this company."))
        try:
            with transaction.atomic():
                serializer.save(company=company, user=user)
        except IntegrityError:
            if Review.objects.filter(company=company, user=user).exists():
                raise ValidationError(_("You have already reviewed this company."))
            raise

    @rate_limit(limit=30, period=3600, scope="reviews-list")
    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        company_id = self.kwargs["company_id"]
        version = get_cache_version(company_id)

        key = make_cache_key(
            "company-reviews",
            company_id,
            version,
            *self.request_cache_parts(request),
        )

        return self.cache_response(
            request,
            key,
            settings.COMPANY_REVIEW_CACHE_TIMEOUT,
            lambda req: super(
                CompanyReviewListCreateView,
                self,
            ).list(req, *args, **kwargs),
        )

    @rate_limit(limit=10, period=3600, scope="reviews-create")
    def create(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().create(request, *args, **kwargs)


class CompanyReviewDetailView(UserLanguageMixin, generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ReviewReadSerializer
    permission_classes: ClassVar[list] = [
        IsAuthenticatedOrReadOnly,
        IsReviewAuthorOrReadOnly,
    ]

    def get_serializer_class(self) -> type[BaseSerializer]:
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return ReviewReadSerializer
        return ReviewWriteSerializer

    lookup_url_kwarg = "review_id"

    def get_queryset(self) -> QuerySet[Review]:
        return Review.objects.filter(
            company_id=self.kwargs["company_id"],
        ).select_related("user", "company")

    @rate_limit(limit=30, period=3600, scope="reviews-detail")
    def retrieve(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().retrieve(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="reviews-update")
    def update(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="reviews-delete")
    def destroy(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().destroy(request, *args, **kwargs)
