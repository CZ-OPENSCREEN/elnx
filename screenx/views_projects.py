from django.db.models import CharField, TextField
from django.urls import reverse_lazy

from screenx.api.serializers import ProjectSerializer
from screenx.forms import ScreenxSerializer

from .base import Browse
from .models import Project, UserToGroup
from .utils_projects import TABLE_FIELDS as TF  # , PROJECT_ACTION_LINKS
from .edit import ProjectEdit



def mainproject_filter(value):
    q = Project.objects.all()
    q = q.filter(
        project_parent_id__isnull=value
    )
    return q.values_list("pk", flat=True)


class ProjectBrowse(Browse):
    model = Project
    serializer = ProjectSerializer
    view_title = "Projects"
    app_namespace = "projects"
    # actions_links = PROJECT_ACTION_LINKS
    browse_include = ["roles", "tags", "financing_model", "status", "user_can_edit", "user_groups"]

    browse_exclude = ["description"]

    detail_include = [
        "type", "status", "experiments", "financing_model",
        "external_ids", "funds", "roles", "children", "attachments",
        "tags", "created_by", "user_can_edit", "parameters",
        "project_parent"
    ]
    add_redirect = True
    table = True

    table_fields = [
        TF["name"], TF["screener"],
        TF["type"], TF["finmodel"], "created",
        Browse.tags_field
    ]
    # table_fields_exclude = ["description", "short_name"]
    on_page = 50

    edit_class = ProjectEdit

    id_detail_title = True

    fulltext_fields = []
    for f in model._meta.fields:
        if isinstance(f, (CharField, TextField)):
            fulltext_fields.append(f.name)
    fulltext_fields.append("projectrole__user__first_name")
    fulltext_fields.append("projectrole__user__last_name")
    fulltext_fields.append("projectrole__user__username")

    filters = {
        "people": {
            "name": "people",
            "label": "Associated user",
            "type": "select",
            "model": "screenx.User",
            "modelAutocomplete": reverse_lazy("model-autocomplete"),
            "filter": lambda value, **kwargs: Project.objects.filter(
                projectrole__user_id__in=value,
            ).values_list(
                "pk", flat=True
            ),
        },
        "main_project": {
            "name": "main_project",
            "label": "Is main project",
            "type": "bool",
            "value": {"value": True},
            # "public": False,
            "filter": mainproject_filter,
        },
    }

    @classmethod
    def get_ids(cls, *args, **kwargs):
        res = cls.model.objects.values_list("pk", flat=True).order_by("pk")
        return res

    prefilters = [
        {
            "name": "main_project",
            "value": {"value": True},
            "label": "Hide subprojects",
            "removable": True,
        }
    ]

    def get_prefilters(self):
        pre = [*self.prefilters]
        if not self.request.user.is_anonymous:
            pre.append({
                "name": "people",
                "value": {"value": [self.request.user.id]},
                "label": "My projects",
                "removable": True,
                "active": False,
            })
        return pre

    def browse_cfg(self):
        ret = super().browse_cfg()
        ret["subprojects"] = True
        return ret

