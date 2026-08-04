from django.core.exceptions import BadRequest
from django.contrib.contenttypes.models import ContentType

from django_filters import CharFilter
from api.filters import FilterSet

from sxmetadata.models import MetadataTemplate


class MetadataTemplateFilter(FilterSet):
    class Meta:
        model = MetadataTemplate
        fields = ['objecttype']
    objecttype_name = CharFilter(method="objecttype_name_filter", label="ContentType name")

    def objecttype_name_filter(self, queryset, name, value):
        try:
            ct = ContentType.objects.get_by_natural_key(*value.lower().split("."))
            return queryset.filter(objecttype=ct)
        except (ContentType.DoesNotExist, TypeError) as e:
            raise BadRequest("Unknown content type: {}".format(value)) from e
