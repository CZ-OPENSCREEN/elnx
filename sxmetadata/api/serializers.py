from rest_framework import serializers

from django.urls import reverse
from django.contrib.contenttypes import models as ctt_models

from api.serializers import ScreenXSerializer
from sxmetadata import models

class ObjectTypeSerializer(serializers.ModelSerializer):
    _label = serializers.CharField(source='model')
    class Meta:
        model = ctt_models.ContentType
        fields = ['_label']

class MetadataSerializerBase(serializers.ModelSerializer):
    metadata = serializers.JSONField()

class MetadataTemplateSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.MetadataTemplate

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['detail_url'] = serializers.SerializerMethodField()
        self.fields['objecttype_obj'] = ObjectTypeSerializer(source='objecttype', read_only=True)

    def get_detail_url(self, obj):
        return reverse("templates:detail", kwargs={"pk": obj.id})
