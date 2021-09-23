from rest_framework import viewsets, views
from rest_framework.response import Response
from rest_framework import exceptions
from rest_framework import mixins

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

    def create(self, request, *args, **kwargs):
        if request.user.has_perm("add_project"):
            return super().create(request, *args, **kwargs)
        else:
            raise exceptions.PermissionDenied("User can't create project.")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if request.user in instance.supervisors.all():
            return super().update(request, *args, **kwargs)
        else:
            raise exceptions.PermissionDenied("User is not supervisor of the project.")


class PlateViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.PlateSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ExperimentViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.ExperimentSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet

    def create(self, request, *args, **kwargs):
        if request.user.has_perm("add_experiment") or request.user.has_perm("add_project"):
            return super().create(request, *args, **kwargs)
        else:
            raise exceptions.PermissionDenied("User can't create experiment.")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if request.user in instance.screeners.all() or request.user in instance.project.supervisors.all():
            return super().update(request, *args, **kwargs)
        else:
            raise exceptions.PermissionDenied("User is not experiment screener or project supervisor.")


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


class AttachmentViewSet(mixins.CreateModelMixin,
                   mixins.RetrieveModelMixin,
                   mixins.ListModelMixin,
                   viewsets.GenericViewSet):
    serializer_class = serializers.AttachmentSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


# views.py
class FundViewSet(viewsets.ReadOnlyModelViewSet):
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


class SampleViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.SampleSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet
