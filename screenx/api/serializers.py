import os

from rest_framework import serializers

from api.serializers import ScreenXSerializer

from .. import models


class UserSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.User
        # extend = [
        #     'username', 'email', 'fullname', 'first_name', 'last_name',
        #     'is_active', 'is_staff', 'is_superuser', 'is_supervisor',
        #     'last_login', 'date_joined'
        # ]
        # default_fields = [*ScreenXSerializer.Meta.default_fields, *extend]

        # fields = [*ScreenXSerializer.Meta.fields, *extend, 'organizations']

        read_only_fields = [
            *ScreenXSerializer.Meta.read_only_fields,
            'username', 'email', 'fullname', 'first_name', 'last_name',
            'is_active', 'is_staff', 'is_superuser', 'is_supervisor',
            'last_login', 'date_joined', 'organizations'
        ]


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
        read_only_fields = [*ScreenXSerializer.Meta.read_only_fields, "filename"]
        model = models.Attachment

    filename = serializers.SerializerMethodField()

    def get_filename(self, obj):
        return os.path.split(obj.file.name)[1]


class AttachmentMixin(serializers.Serializer):
    attachments = serializers.SerializerMethodField()

    def get_attachments(self, obj):
        return AttachmentSerializer(models.Attachment.get_attachments(obj), many=True).data
