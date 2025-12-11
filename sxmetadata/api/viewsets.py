from api.views import ReadOnlyModelViewSet

from . import serializers
from . import filters


class MetadataTemplateViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.MetadataTemplateSerializer
    filterset_class = filters.MetadataTemplateFilter
