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
from .views_utils import TABLE_FIELDS as TF


class TemplateBrowse(Browse):
    model = MetadataTemplate
    serializer = serializers.MetadataTemplateSerializer
    app_namespace = "templates"
    view_title = "Metadata Templates"
    table = True
    browse_include = ["tags"]

    edit_class = TemplateEdit
    detail_include = ["user", "user_groups", "tags"]

    table_fields = [
        TF["name"], TF["objecttype"], "created", Browse.tags_field
    ]

    id_detail_title = True
