from rest_framework import serializers

from api.serializers import ScreenXSerializer

from sxnotebook import models


class RecordSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Record


class RecordVersionSerialzier(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordVersion