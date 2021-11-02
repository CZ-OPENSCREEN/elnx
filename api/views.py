from rest_framework import viewsets, views
from rest_framework.response import Response
from rest_framework import exceptions
from rest_framework import mixins

from . import serializers, filters
from sxcm import serializers as sxcm_serializers

from sxcm import models

from ontology import utils


class ReadOnlyModelViewSet(mixins.RetrieveModelMixin,
                           viewsets.GenericViewSet):
    exclude = set()

    def get_list_param(self, request, param):
        if f"{param}[]" in request.query_params:
            values = set(request.query_params.getlist(f"{param}[]"))
        else:
            values = set()
        if param in request.query_params:
            values.update(set(request.query_params.get(param).split(",")))
        return values

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        allowed = self.get_list_param(request, "allowed")
        if not allowed:
            enrich = self.get_list_param(request, "enrich")
            allowed = [*self.serializer_class.Meta.default_fields, *enrich]
            exclude = {*self.exclude, *self.get_list_param(request, "exclude")} - {*enrich}
        else:
            exclude = {}
        page = self.paginate_queryset(queryset)

        if page is not None:
            serializer = self.get_serializer(page, many=True, allowed=allowed, exclude=exclude)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True, allowed=allowed, exclude=exclude)
        return Response(serializer.data)


class ModelViewSet(mixins.CreateModelMixin,
                   mixins.UpdateModelMixin,
                   mixins.DestroyModelMixin,
                   ReadOnlyModelViewSet):
    pass


class UserViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.UserSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.UserFilter


class OrganizationViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.OrganizationSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.OrganizationFilter


class ProjectViewSet(ModelViewSet):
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

    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)


class ExperimentViewSet(ModelViewSet):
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

    # def list(self, request, *args, **kwargs):
    #     return super().list(request, *args, **kwargs)

class ProjectTypeViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectTypeSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ProjectStateViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectStatusSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class FinancingPolicyViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.FinancingModelSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ExperimentStageViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ExperimentStageSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet


class ExperimentTypeViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ExperimentTypeSerializer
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
class FundViewSet(ReadOnlyModelViewSet):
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


class SampleViewSet(ReadOnlyModelViewSet):
    serializer_class = sxcm_serializers.SampleSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id").select_related()
    filterset_class = filters.FilterSet

    exclude = {"barcodes",}


class PlateViewSet(ReadOnlyModelViewSet):
    serializer_class = sxcm_serializers.PlateSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet

    exclude = {"platesamples",}


class ReformatViewSet(ReadOnlyModelViewSet):
    serializer_class = sxcm_serializers.ReformatSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")
    filterset_class = filters.FilterSet

    exclude = {"plates",}