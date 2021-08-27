from rest_framework import viewsets
from rest_framework import permissions

from django.db import models as django_models

from screenx import models as sx_models
from sxcm import models as cm_models
from sxassay import models as as_models
from . import serializers, filters

import django_filters

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.UserSerializer
    queryset = serializer_class.Meta.model.objects.all()
    filterset_class = filters.UserFilter

    def get_queryset(self):
        queryset = super().get_queryset()
        print(self.kwargs)
        return self.queryset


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
    serializer_class = serializers.ProjectStatusSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")

class FinancingPolicyViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.FinancingModelSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
