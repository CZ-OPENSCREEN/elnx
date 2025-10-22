from rest_framework import serializers

from api.serializers import ScreenXSerializer
from sxmetadata import models

class MetadataSerializerBase(serializers.ModelSerializer):
    metadata = serializers.JSONField()

class MetadataTemplateSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.MetadataTemplate
