from api.views import ReadOnlyModelViewSet
from . import serializers


class DeviceViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.DeviceSerializer
