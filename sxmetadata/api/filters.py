from api.filters import FilterSet
from sxmetadata.models import MetadataTemplate

class MetadataTemplateFilter(FilterSet):
    class Meta:
        model = MetadataTemplate
        fields = ['objecttype']