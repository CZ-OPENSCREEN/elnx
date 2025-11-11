import django_filters
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django_utils.middleware import get_current_user
from functools import reduce
import operator


from api.filters import FilterSet

from .. import models


class OrganizationFilter(FilterSet):
    class Meta:
        model = models.Organization
        fields = []

    user = django_filters.ModelChoiceFilter(queryset=models.User.objects.all(), label="User")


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


class ContentTypeFilter(FilterSet):
    class Meta:
        model = ContentType
        fields = []

    can_be_metadated = django_filters.BooleanFilter(
        method='get_can_be_metadata', label="Can serve as metadata"
    )

    can_be_templated = django_filters.BooleanFilter(
        method='get_can_be_templated', label="Template can be created for this type"
    )

    metadata_model_query = tuple(
        Q(app_label=app) & Q(model=model) for (app, model) in
        (
            ("screenx", "project"),
            ("sxassay", "experiment"),
        )
    )

    def get_can_be_metadata(self, queryset, codename, value):
        user = get_current_user()
        # TODO solve problem of user in many groups
        if value:
            return queryset.filter(linkablecontenttype__user_groups__in=user.user_groups.all())
        else:
            return queryset.exclude(linkablecontenttype__user_groups__in=user.user_groups.all())

    def get_can_be_templated(self, queryset, codename, value):
        user = get_current_user()
        # TODO solve problem of user in many groups
        if value:
            return queryset.filter(templateablecontenttype__user_groups__in=user.user_groups.all())
        else:
            return queryset.exclude(templateablecontenttype__user_groups__in=user.user_groups.all())
