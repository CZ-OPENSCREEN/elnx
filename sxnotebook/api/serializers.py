from rest_framework import serializers

from api.serializers import ScreenXSerializer

from sxnotebook import models


class RecordVersionSerialzier(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordVersion


class RecordSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Record

    latest = serializers.SerializerMethodField()

    def get_latest(self, obj):
        return RecordVersionSerialzier(obj.recordversion_set.get(latest=True)).data


class CollectionSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Collection

    url = serializers.CharField()
