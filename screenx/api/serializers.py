import os

from rest_framework import serializers

from .. import models
from api.serializers import ScreenXSerializer


class UserSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.User

    fullname = serializers.CharField(read_only=True)


class OrganizationSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Organization
        # default_fields = [*ScreenXSerializer.Meta.default_fields, 'name']
        # fields = [*ScreenXSerializer.Meta.fields, 'name']


class AttachmentSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        # default_fields = [
        #     *ScreenXSerializer.Meta.default_fields, "type", "object_id",
        #     "objecttype", "filename", "file"
        # ]
        # fields = [
        #     *ScreenXSerializer.Meta.fields, "type", "object_id", "objecttype", "filename", "file"
        # ]
        # read_only_fields = [*ScreenXSerializer.Meta.read_only_fields, "filename"]
        model = models.Attachment

    filename = serializers.SerializerMethodField()

    def get_filename(self, obj):
        return os.path.split(obj.file.name)[1]


class AttachmentMixin(serializers.Serializer):
    attachments = serializers.SerializerMethodField()

    def get_attachments(self, obj):
        return AttachmentSerializer(
            models.Attachment.get_attachments(obj), many=True
        ).data

    def update(self, instance, validated_data):
        super().update(instance, validated_data)

        attachments = set(a["id"] for a in self.initial_data["attachments"] if "id" in a)
        for r in models.Attachment.get_attachments(instance):
            if r.pk not in attachments:
                r.delete()

        return instance
