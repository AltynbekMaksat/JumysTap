from typing import ClassVar

from django.conf import settings
from django.core.cache import cache
from django.shortcuts import get_object_or_404
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from settings.rate_limit import rate_limit

from .cache_utils import get_cache_version, make_cache_key
from .language import get_requested_language
from .models import Company, Review
from .permissions import (
    IsCompanyOwnerOrReadOnly,
    IsEmployerOrReadOnly,
    IsReviewAuthorOrReadOnly,
)
from .serializers import CompanySerializer, ReviewSerializer


class CompanyCacheMixin:
    def cache_response(self, request, key, timeout, callback):
        cache_data = cache.get(key)

        if cache_data is not None:
            return Response(cache_data)

        response = callback(request)

        if response.status_code == 200:
            cache.set(key, response.data, timeout)

        return response

    def request_cache_parts(self, request):
        user = request.user
        user_id = user.pk if user.is_authenticated else "anonymous"

        return (
            get_requested_language(request),
            user_id,
            request.get_full_path(),
        )


class CompanyViewSet(CompanyCacheMixin, viewsets.ModelViewSet):
    queryset = Company.objects.select_related("owner").all()
    serializer_class = CompanySerializer
    permission_classes: ClassVar[list] = [
        IsEmployerOrReadOnly,
        IsCompanyOwnerOrReadOnly,
    ]

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    @rate_limit(limit=100, period=3600, scope="companies-list")
    def list(self, request, *args, **kwargs):
        version = cache.get("companies:list:version", 1)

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
    def retrieve(self, request, *args, **kwargs):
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
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="companies-update")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=30, period=3600, scope="companies-delete")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class CompanyReviewListCreateView(CompanyCacheMixin, generics.ListCreateAPIView):
    serializer_class = ReviewSerializer
    permission_classes: ClassVar[list] = [IsAuthenticatedOrReadOnly]

    def get_company(self):
        return get_object_or_404(
            Company,
            pk=self.kwargs["company_id"],
        )

    def get_queryset(self):
        return Review.objects.filter(
            company=self.get_company(),
        ).select_related("user", "company")

    def perform_create(self, serializer):
        serializer.save(
            company=self.get_company(),
            user=self.request.user,
        )

    @rate_limit(limit=30, period=3600, scope="reviews-list")
    def list(self, request, *args, **kwargs):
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
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)


class CompanyReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ReviewSerializer
    permission_classes: ClassVar[list] = [
        IsAuthenticatedOrReadOnly,
        IsReviewAuthorOrReadOnly,
    ]

    lookup_url_kwarg = "review_id"

    def get_queryset(self):
        return Review.objects.filter(
            company_id=self.kwargs["company_id"],
        ).select_related("user", "company")

    @rate_limit(limit=30, period=3600, scope="reviews-detail")
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="reviews-update")
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @rate_limit(limit=20, period=3600, scope="reviews-delete")
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)
