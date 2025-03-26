from rest_framework import serializers
from api.serializers import ScreenXSerializer

from .. import models


class DeviceSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Device
