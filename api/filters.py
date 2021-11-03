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
    def filter(self, qs, value):
        if value not in (None, ''):
            integers = [int(v) for v in value.split(',')]
            return qs.filter(**{'%s__%s' % (self.field_name, self.lookup_expr): integers})
        return qs


class FilterSet(django_filters.rest_framework.FilterSet):
    ids = ListFilter(field_name="id", lookup_expr='in')


class UserFilter(FilterSet):
    class Meta:
        model = models.User
        fields = {
            'is_staff': ['exact'],
            'is_superuser': ['exact'],
        }

    is_screener = django_filters.BooleanFilter(
        method='has_perm', label="Screener status", field_name="add_experiment"
    )
    is_supervisor = django_filters.BooleanFilter(
        method='has_perm', label="Supervisor status", field_name="add_project"
    )

    def has_perm(self, queryset, codename, value):
        if value:
            return queryset.filter(
                Q(is_superuser=True)
                | Q(user_permissions__codename=codename)
                | Q(groups__permissions__codename=codename)
            ).distinct()
        else:
            return queryset.exclude(
                Q(is_superuser=True)
                | Q(user_permissions__codename=codename)
                | Q(groups__permissions__codename=codename)
            ).distinct()


class OrganizationFilter(FilterSet):
    class Meta:
        model = models.Organization
        fields = []

    user = django_filters.ModelChoiceFilter(queryset=models.User.objects.all(), label="User")
