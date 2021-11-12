from rest_framework import mixins
from rest_framework.viewsets import ViewSet, GenericViewSet
from rest_framework.response import Response

from api.views import ReadOnlyModelViewSet

from ontology import utils

from . import serializers, filters
from .. import models

from api.serializers import AttachmentSerializer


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
    GenericViewSet
):
    serializer_class = AttachmentSerializer

    def get_queryset(self):
        return models.Attachment.objects.all().order_by("id")


class OntologiesViewSet(ViewSet):

    def list(self, request):
        res = []
        for ont in utils.get_ontologies(True):
            res.append({
                "value": ont["name"],
                "name": ont["name"],
                "label": ont["label"],
            })
        return Response(res)
