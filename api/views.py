from rest_framework import viewsets, views
from rest_framework.response import Response

from . import serializers, filters

from ontology import utils

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.UserSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.UserFilter


class OrganizationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.OrganizationSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.OrganizationFilter


class ProjectViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.ProjectSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class PlateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.PlateSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ExperimentViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.ExperimentSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ProjectTypeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectTypeSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ProjectStateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectStatusSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class FinancingPolicyViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.FinancingModelSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ExperimentStageViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.ExperimentStageSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class AttachmentViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.AttachmentSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet
    """
    A viewset that provides default `create()`, `retrieve()`, `update()`,
    `partial_update()`, `destroy()` and `list()` actions.
    """


# views.py
class FundViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.FundSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class OntologiesViewSet(viewsets.ViewSet):

    def list(self, request):
        res = []
        for ont in utils.get_ontologies(True):
            res.append({
                "value": ont["name"],
                "name": ont["name"],
                "label": ont["label"],
            })
        return Response(res)
