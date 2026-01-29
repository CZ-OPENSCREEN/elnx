from rest_framework import serializers

from django.urls import reverse
from django.contrib.contenttypes import models as ctt_models

from api.serializers import ScreenXSerializer
from sxmetadata import models


class ObjectTypeSerializer(serializers.ModelSerializer):
    _label = serializers.CharField(source='model')

    class Meta:
        model = ctt_models.ContentType
        fields = ['id', '_label']


class MetadataSerializerBase(serializers.ModelSerializer):
    metadata = serializers.JSONField()


class MetadataTemplateSerializer(ScreenXSerializer):
    user = serializers.SerializerMethodField()

    # Helper method to avoid circular import
    # TODO: refactor base serializers to avoid this
    def get_user(self, obj):
        from screenx.api.serializers import UserSerializer
        return UserSerializer(obj.user).data

    class Meta(ScreenXSerializer.Meta):
        model = models.MetadataTemplate

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['detail_url'] = serializers.SerializerMethodField()
        self.fields['objecttype'] = ObjectTypeSerializer()

    def get_detail_url(self, obj):
        return reverse("templates:detail", kwargs={"pk": obj.id})
