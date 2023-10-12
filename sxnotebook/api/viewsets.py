from api.views import ReadOnlyModelViewSet
from . import serializers


class RecordViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.RecordSerializer


# class RecordVersionViewSet(ReadOnlyModelViewSet):
#     serializer_class = serializers.RecordVersionSerializer
