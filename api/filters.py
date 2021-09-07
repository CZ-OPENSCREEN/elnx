import django_filters
from rest_framework import filters
from screenx import models
from django.db.models import Q

class UserFilter(django_filters.rest_framework.FilterSet):
    class Meta:
        model = models.User
        fields = ['is_staff', 'is_superuser']

    is_screener = django_filters.BooleanFilter(method='has_perm', field_name="add_experiment", label="Screener status")
    is_supervisor = django_filters.BooleanFilter(method='has_perm', field_name="add_project", label="Supervisor status")

    def has_perm(self, queryset, codename, value):
        if value:
            return queryset.filter(
                Q(is_superuser=True) |
                Q(user_permissions__codename=codename) |
                Q(groups__permissions__codename=codename)
            )
        else:
            return queryset.exclude(
                Q(is_superuser=True) |
                Q(user_permissions__codename=codename) |
                Q(groups__permissions__codename=codename)
            )

class OrganizationFilter(django_filters.rest_framework.FilterSet):
    class Meta:
        model = models.Organization
        fields = []

    user = django_filters.ModelChoiceFilter(queryset=models.User.objects.all(), label="User")
