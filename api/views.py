from rest_framework import viewsets, views
from rest_framework import permissions
from rest_framework.response import Response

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
        return queryset


class OrganizationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.OrganizationSerializer
    queryset = serializer_class.Meta.model.objects.all()
    filterset_class = filters.OrganizationFilter

    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectSerializer
    queryset = serializer_class.Meta.model.objects.all()

    def list(self, request, *args, **kwargs):
        if "ids[]" in request.GET:
            queryset = self.filter_queryset(self.get_queryset().filter(id__in=request.GET.getlist("ids[]")))

            page = self.paginate_queryset(queryset)
            if page is not None:
                serializer = self.get_serializer(page, many=True)
                return self.get_paginated_response(serializer.data)

            serializer = self.get_serializer(queryset, many=True)
            return Response(serializer.data)
        else:
            return super().list(request, *args, **kwargs)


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


class ExperimentStageViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ExperimentStageSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")


class AttachmentViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.AttachmentSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    """
    A viewset that provides default `create()`, `retrieve()`, `update()`,
    `partial_update()`, `destroy()` and `list()` actions.
    """


# views.py
class FundViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.FundSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
