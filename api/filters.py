import django_filters
from screenx import models
from django.db.models import Q
from django_filters.rest_framework import DjangoFilterBackend
from collections import OrderedDict


class ListDjangoFilterBackend(DjangoFilterBackend):

    def get_filterset_kwargs(self, request, queryset, view):
        params = OrderedDict()
        for key in request.query_params.keys():
            if key.endswith("[]"):
                item = ",".join(request.query_params.getlist(key))
                short_key = key[:-2]
            else:
                short_key = key
                item = request.query_params.get(key)
            if short_key in params:
                params[short_key] = f"{params[short_key]},{item}"
            else:
                params[short_key] = item

        return {
            'data': params,
            'queryset': queryset,
            'request': request,
        }


class ListFilter(django_filters.Filter):

    def __init__(self, *args, type=int, **kwargs):
        super().__init__(*args, **kwargs)
        self.type = type

    def filter(self, qs, value):
        if value not in (None, ''):
            bits = [self.type(v) for v in value.split(',')]
            return qs.filter(**{f'{self.field_name}__{self.lookup_expr}': bits})
        return qs


class FilterSet(django_filters.rest_framework.FilterSet):
    ids = ListFilter(field_name="id", lookup_expr='in')
