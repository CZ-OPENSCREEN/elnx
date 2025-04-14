from api.views import ReadOnlyModelViewSet

from . import serializers


class MetadataTemplateViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.MetadataTemplateSerializer
