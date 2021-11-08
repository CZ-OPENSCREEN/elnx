from rest_framework import viewsets  # , views
from rest_framework.response import Response
from rest_framework import mixins

from . import filters


class ReadOnlyModelViewSet(viewsets.GenericViewSet):

    filterset_class = filters.FilterSet

    def get_list_param(self, request, param):
        values = set()
        if f"{param}[]" in request.query_params:
            values.update(set(request.query_params.getlist(f"{param}[]")))
        if param in request.query_params:
            values.update(set(request.query_params.get(param).split(",")))
        return values

    def get_model(self):
        return self.serializer_class.Meta.model

    def get_queryset(self):
        return self.get_model().objects.order_by("pk")

    def serializer_params(self, request):
        return {
            "allowed": self.get_list_param(request, "allowed") or None,
            "include": self.get_list_param(request, "include") or None,
            "exclude": self.get_list_param(request, "exclude") or None,
        }

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, **self.serializer_params(request))
        return Response(serializer.data)

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())

        serializer_params = self.serializer_params(request)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True, **serializer_params)
            ret = self.get_paginated_response(serializer.data)
            labels = False
            try:
                labels = bool(int(request.query_params.get("field_labels", "0")))
            except Exception:
                pass
            if labels:
                labels_values = {}
                for field in self.get_model()._meta.fields:
                    labels_values[field.name] = field.verbose_name or field.name
                ret.data["labels"] = labels_values
            return ret

        serializer = self.get_serializer(queryset, many=True, **serializer_params)
        return Response(serializer.data)


class ModelViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    ReadOnlyModelViewSet
):
    pass
