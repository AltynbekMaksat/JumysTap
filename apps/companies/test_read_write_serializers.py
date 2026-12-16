from django.test import SimpleTestCase
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from .serializers import (
    CompanyReadSerializer,
    CompanyWriteSerializer,
    ReviewReadSerializer,
    ReviewWriteSerializer,
)
from .views import CompanyReviewDetailView, CompanyReviewListCreateView, CompanyViewSet


class SerializerSelectionTests(SimpleTestCase):
    def setUp(self) -> None:
        self.factory = APIRequestFactory()

    def test_company_read_write_serializers(self) -> None:
        view = CompanyViewSet()

        view.action = "list"
        self.assertIs(
            view.get_serializer_class(),
            CompanyReadSerializer,
        )

        view.action = "create"
        self.assertIs(
            view.get_serializer_class(),
            CompanyWriteSerializer,
        )

    def test_review_list_create_serializers(self) -> None:
        view = CompanyReviewListCreateView()

        view.request = Request(self.factory.get("/reviews/"))
        self.assertIs(
            view.get_serializer_class(),
            ReviewReadSerializer,
        )

        view.request = Request(self.factory.post("/reviews"))
        self.assertIs(
            view.get_serializer_class(),
            ReviewWriteSerializer,
        )

    def test_review_detail_serializers(self) -> None:
        view = CompanyReviewDetailView()

        view.request = Request(self.factory.get("/reviews/1/"))
        self.assertIs(
            view.get_serializer_class(),
            ReviewReadSerializer,
        )

        view.request = Request(self.factory.patch("/reviews/1/", {}))
        self.assertIs(
            view.get_serializer_class(),
            ReviewWriteSerializer,
        )
