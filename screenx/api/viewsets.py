from django.apps import apps

from rest_framework import mixins
from rest_framework.permissions import IsAuthenticated
from rest_framework.viewsets import ViewSet, GenericViewSet
from rest_framework.response import Response
from rest_framework import status

from api.views import ReadOnlyModelViewSet

if apps.is_installed("ontology"):
    from ontology import utils as ontology_utils
else:
    ontology_utils = None


from . import serializers, filters
from .. import models


class UserViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.UserSerializer
    filterset_class = filters.UserFilter


class OrganizationViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.OrganizationSerializer
    filterset_class = filters.OrganizationFilter


class AttachmentViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet
):
    serializer_class = serializers.AttachmentSerializer

    def get_queryset(self):
        return models.Attachment.objects.all().order_by("id")

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data, include=["filename"])
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        return Response(serializer.data, status=status.HTTP_201_CREATED, headers=headers)


class OntologiesViewSet(ViewSet):

    permission_classes = (IsAuthenticated,)

    def list(self, request):
        res = []
        if ontology_utils:
            for ont in ontology_utils.get_ontologies(True):
                res.append({
                    "value": ont["name"],
                    "name": ont["name"],
                    "label": ont["label"],
                })
        return Response(res)


class ProjectViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ProjectSerializer


class ContentTypeViewSet(ReadOnlyModelViewSet):
    serializer_class = serializers.ContentTypeSerializer
    filterset_class = filters.ContentTypeFilter
