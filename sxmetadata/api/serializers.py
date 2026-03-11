from rest_framework import serializers

from django.urls import reverse

from api.serializers import ScreenXSerializer
from screenx.api.serializers import ContentTypeSerializer
from sxmetadata import models


class MetadataSerializerBase(serializers.ModelSerializer):
    metadata = serializers.JSONField()


class MetadataTemplateSerializer(ScreenXSerializer):

    class Meta(ScreenXSerializer.Meta):
        model = models.MetadataTemplate

    user = serializers.SerializerMethodField()
    user_id = serializers.IntegerField()
    detail_url = serializers.SerializerMethodField()
    objecttype = ContentTypeSerializer(include=("_label",))

    # Helper method to avoid circular import
    # TODO: refactor base serializers to avoid this
    def get_user(self, obj):
        from screenx.api.serializers import UserSerializer
        return UserSerializer(obj.user).data

    def get_detail_url(self, obj):
        return reverse("templates:detail", kwargs={"pk": obj.id})
