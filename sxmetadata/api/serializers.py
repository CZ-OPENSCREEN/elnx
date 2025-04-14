from api.serializers import ScreenXSerializer
from sxmetadata import models


class MetadataTemplateSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.MetadataTemplate
