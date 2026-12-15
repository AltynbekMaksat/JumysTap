from typing import Any
from rest_framework.serializers import BaseSerializer

class ActionSerializerMixin:
    """ Selects distinct serializers for list, retrieve, and write actions."""

    serializer_classes: dict[str, type[BaseSerializer[Any]]] = {}

    def get_serializer_class(self) -> type[BaseSerializer[Any]]:
        action = getattr(self, "action", None)
        if action in self.serializer_classes:
            return self.serializer_classes[action]
        if (
            action in ("create", "update", "partial_update")
            and "write" in self.serializer_classes
        ):
            return self.serializer_classes["write"]
        if action in ("list", "retrieve") and "read" in self.serializer_classes:
            return self.serializer_classes["read"]
        return super().get_serializer_class()