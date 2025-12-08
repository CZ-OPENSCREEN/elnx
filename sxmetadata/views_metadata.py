import json

from django.views import View
from django.http import JsonResponse, Http404
from django.db.models import Q
from django.db import transaction
from django.core.exceptions import PermissionDenied

from sxmetadata.api import serializers
from screenx.base import Browse
from screenx.models import UserGroup
from .edit import TemplateEdit

from .models import MetadataTemplate


class TemplateBrowse(Browse):
    model = MetadataTemplate
    serializer = serializers.MetadataTemplateSerializer
    app_namespace = "templates"
    view_title = "Metadata Templates"
    table = True

    edit_class = TemplateEdit
    detail_include = ["user_groups"]
