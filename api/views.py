import json
from collections import OrderedDict

from rest_framework import viewsets  # , views
from rest_framework.response import Response
# from rest_framework import mixins
from rest_framework import status
from rest_framework.settings import api_settings
# from rest_framework.renderers import JSONRenderer

from . import filters


class ReadOnlyModelViewSet(viewsets.GenericViewSet):

    filterset_class = filters.FilterSet

    # specify additional ID fields to filter by
    # [(param, attribute), (...), ...]
    id_fields = None

    def get_list_param(self, request, param):
        values = OrderedDict()  # simulates OrderedSet functionality
        if f"{param}[]" in request.query_params:
            values.update(
                OrderedDict(
                    [
                        (p, None) for p in request.query_params.getlist(f"{param}[]")
                    ]
                )
            )
        if param in request.query_params:
            val = request.query_params.get(param)
            if val:
                try:
                    val = json.loads(val)
                except ValueError:
                    val = val.split(",")
                if not isinstance(val, list):
                    val = [val]
                values.update(
                    OrderedDict([(v, None) for v in val])
                )
        return list(values.keys())

    def get_model(self):
        return self.serializer_class.Meta.model

    def get_queryset(self):
        return self.get_model().objects.order_by("pk")

    def serializer_params(self, request):
        include, hooks = [], []
        for i in self.get_list_param(request, "include"):
            # TODO: what about `allowed`?
            if i in self.serializer_class._hooks:
                hooks.append(i)
            else:
                include.append(i)
        return {
            "allowed": self.get_list_param(request, "allowed") or None,
            "include": include or None,
            "exclude": self.get_list_param(request, "exclude") or None,
            "hooks": hooks or None,
            "include_params": json.loads(request.query_params.get("include_params") or "{}"),
        }

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, **self.serializer_params(request))
        return Response(serializer.data)

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())

        serializer_params = self.serializer_params(request)

        # if ID filter was used, orders result by IDs given
        id_field = "pk"
        ids = self.get_list_param(request, "ids")
        if not ids and self.id_fields:
            for attr, fld in self.id_fields:
                ids = self.get_list_param(request, attr)
                if ids:
                    id_field = fld
                    break
        # if ids:
        #     Model = self.get_model()
        #     clauses = []
        #     for idx, i in enumerate(ids):
        #         if id_field:
        #             field_name = Model._meta.get_field(id_field).name
        #         else:
        #             field_name = Model._meta.pk.name
        #         clauses.append(
        #             f"WHEN {Model._meta.db_table}.{field_name}='{i}' THEN {idx}"
        #         )
        #     clauses.append(f"ELSE {len(ids)}")
        #     queryset = queryset.extra(
        #         select={"_ordering": f"CASE {' '.join(clauses)} END"},
        #         order_by=("_ordering", )
        #     )

        page = self.paginate_queryset(queryset)
        if ids:
            try:
                ids = [int(i) for i in ids]
            except (ValueError, TypeError):
                pass
            id2idx = {id: idx for idx, id in enumerate(ids)}
            page = sorted(page, key=lambda x: id2idx.get(getattr(x, id_field)))
        if page is not None:
            serializer = self.get_serializer(page, many=True, **serializer_params)
            ret = self.get_paginated_response(serializer.data)
            labels = False
            try:
                labels = bool(int(request.query_params.get("field_labels", "0")))
            except ValueError:
                pass
            if labels:
                labels_values = {}
                for field in self.get_model()._meta.fields:
                    labels_values[field.name] = field.verbose_name or field.name.capitalize()
                ret.data["labels"] = labels_values
            return ret
        serializer = self.get_serializer(queryset, many=True, **serializer_params)
        return Response(serializer.data)


class ModelViewSet(
    ReadOnlyModelViewSet
):
    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(
            instance, data=request.data, partial=partial, allowed=["all"]
        )
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)

        if getattr(instance, '_prefetched_objects_cache', None):
            # If 'prefetch_related' has been applied to a queryset, we need to
            # forcibly invalidate the prefetch cache on the instance.
            instance._prefetched_objects_cache = {}

        return Response(serializer.data)

    def perform_update(self, serializer):
        serializer.save()

    def partial_update(self, request, *args, **kwargs):
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, allowed=["all"])
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    def perform_create(self, serializer):
        serializer.save()

    def get_success_headers(self, data):
        try:
            return {'Location': str(data[api_settings.URL_FIELD_NAME])}
        except (TypeError, KeyError):
            return {}
