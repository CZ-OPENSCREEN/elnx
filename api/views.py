from rest_framework import viewsets
from rest_framework import permissions

from django.db import models as django_models

from screenx import models as sx_models
from sxcm import models as cm_models
from sxassay import models as as_models
from . import serializers

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.UserSerializer
    queryset = serializer_class.Meta.model.objects.all()


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectSerializer
    queryset = serializer_class.Meta.model.objects.all()

class PlateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.PlateSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")

class ExperimentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ExperimentSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")

class ProjectTypeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectTypeSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")

class ProjectStateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectStateSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")

class FinancingPolicyViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.FinancingPolicySerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
