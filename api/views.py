from django.db.models import F

from rest_framework import viewsets  # , views
from rest_framework.response import Response
from rest_framework import exceptions
from rest_framework import mixins

from . import serializers, filters
from sxcm import serializers as sxcm_serializers

from ontology import utils


class ReadOnlyModelViewSet(viewsets.GenericViewSet):

    filterset_class = filters.FilterSet

    def get_list_param(self, request, param):
        values = set()
        if f"{param}[]" in request.query_params:
            values.update(set(request.query_params.getlist(f"{param}[]")))
        if param in request.query_params:
            values.update(set(request.query_params.get(param).split(",")))
        return values

    def get_model(self):
        return self.serializer_class.Meta.model

    def get_queryset(self):
        return self.get_model().objects.order_by("pk")

    def serializer_params(self, request):
        return {
            "allowed": self.get_list_param(request, "allowed") or None,
            "include": self.get_list_param(request, "include") or None,
            "exclude": self.get_list_param(request, "exclude") or None,
        }

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance, **self.serializer_params(request))
        return Response(serializer.data)

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())

        serializer_params = self.serializer_params(request)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True, **serializer_params)
            ret = self.get_paginated_response(serializer.data)
            labels = {}
            for field in self.get_model()._meta.fields:
                labels[field.name] = field.verbose_name or field.name
            ret.data["labels"] = labels
            return ret

        serializer = self.get_serializer(queryset, many=True, **serializer_params)
        return Response(serializer.data)


class ModelViewSet(
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    ReadOnlyModelViewSet
):
    pass


class UserViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.UserSerializer
    filterset_class = filters.UserFilter


class OrganizationViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.OrganizationSerializer
    filterset_class = filters.OrganizationFilter


class ProjectViewSet(ModelViewSet):
    serializer_class = serializers.ProjectSerializer
    queryset = serializer_class.Meta.model.objects.order_by("id")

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

    def create(self, request, *args, **kwargs):
        if request.user.has_perm("add_experiment") or request.user.has_perm("add_project"):
            return super().create(request, *args, **kwargs)
        else:
            raise exceptions.PermissionDenied("User can't create experiment.")

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        return super().update(request, *args, **kwargs)
        if (
            request.user in instance.screeners.all()
            or request.user in instance.project.supervisors.all()
        ):
            return super().update(request, *args, **kwargs)
        else:
            raise exceptions.PermissionDenied(
                "User is not experiment screener or project supervisor."
            )


class ProjectTypeViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectTypeSerializer


class ProjectStateViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectStatusSerializer


class FinancingPolicyViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.FinancingModelSerializer


class ExperimentStageViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ExperimentStageSerializer


class ExperimentTypeViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ExperimentTypeSerializer


class AttachmentViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet
):
    serializer_class = serializers.AttachmentSerializer


class FundViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.FundSerializer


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

    def get_queryset(self):
        res = super().get_queryset()
        res = res.select_related("structure").annotate(inchikey=F("structure__inchikey"))
        return res


class PlateViewSet(ReadOnlyModelViewSet):
    serializer_class = sxcm_serializers.PlateSerializer


class ReformatViewSet(ReadOnlyModelViewSet):
    serializer_class = sxcm_serializers.ReformatSerializer


class StructureViewSet(ReadOnlyModelViewSet):
    serializer_class = sxcm_serializers.StructureSerializer
