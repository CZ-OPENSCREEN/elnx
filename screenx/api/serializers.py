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


