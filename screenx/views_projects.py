from django.db.models import Q, CharField, TextField
from django.urls import reverse_lazy, reverse
from django.apps import apps
from django.http import JsonResponse

from screenx.api.serializers import ProjectSerializer
from screenx.forms import ScreenxSerializer

from django_utils.urls import path as ppath

from .base import Browse
from .models import Project, UserGroup, UserToGroup, ProjectParameterTypes
from .utils_projects import TABLE_FIELDS as TF, PROJECT_ACTION_LINKS
from .edit import ProjectEdit, OntoDefinition
from .forms_edit import get_project_form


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
    actions_links = PROJECT_ACTION_LINKS
    browse_include = ["roles", "tags", "financing_model", "status", "user_can_edit"]

    if apps.is_installed("sxnotebook"):
        browse_include.append('notebook')

    browse_exclude = ["description"]

    detail_include = [
        "type", "status", "experiments", "financing_model",
        "external_ids", "funds", "roles", "children", "attachments",
        "notebook", "tags", "created_by", "user_can_edit", "parameters",
        "parameter_types", "project_parent"
    ]
    add_redirect = True
    table = True

    table_fields = [
        TF["name"], TF.get("notebook"), TF["screener"],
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
    def ontofilter(cls, name):
        def filter(value, **kwargs):
            null_in = not all(v["value"] for v in value)
            null_ids = []
            if null_in:
                null_ids = list(Project.objects.filter(
                    ~Q(parameters__name=name)
                ).values_list("pk", flat=True))
            return Project.objects.filter(
                Q(
                    parameters__name=name,
                    parameters__label__in=[v["label"] for v in value if v["value"]]
                ) | Q(
                    pk__in=null_ids
                )
            ).values_list("pk", flat=True)

        return filter

    @classmethod
    def get_filter(cls, name):
        if name in ProjectParameterTypes.objects.values_list("name", flat=True):
            af = cls.get_onto_filters()
            return af[name]
        else:
            return super().get_filter(name)

    @classmethod
    def get_onto_filters(cls):
        res = {
            exp_type.name: {
                "name": exp_type.name,
                "label": exp_type.label,
                "type": "ontologyselect",
                "ontology": exp_type.ontology,
                "subset": exp_type.subset,
                "suggestionUrl": "projects:ontology-suggestion",
                "filter": cls.ontofilter(exp_type.name)
            } for exp_type in ProjectParameterTypes.objects.all()
        }
        return res

    @classmethod
    def get_all_filters(cls):
        res = super().get_all_filters()
        res.update(cls.get_onto_filters())
        return res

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
        if self.request.user:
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

    def init_data(self):
        ret = super().init_data()
        # group_head = []
        for ugid, name in UserToGroup.objects.filter(
            user=self.request.user, head=True
        ).values_list(
            "usergroup_id", "usergroup__name"
        ):
            ret["actionsLinks"].append((
                f"{name} ontology settings",
                reverse("projects:onto-definition", args=(ugid,)),
                "far fa-sitemap"
            ))

        # print(ret["actionsLinks"])

        #     group_head.append({"pk": ugid, "name": name})
        # ret["group_head"] = group_head
        return ret

    @classmethod
    def get_project_onto_fields(cls, req, grp):
        form = get_project_form(usergroup=UserGroup.objects.get(pk=grp))()
        ser = ScreenxSerializer(form)
        return JsonResponse({
            "fields": [
                {"name": fn, "field": f}
                for fn, f in ser.get_fields().items() if f["widget"] == "OntologySelect"
            ]
        })

    @classmethod
    def urls(cls):
        ret = super().urls()
        ret.extend([
            ppath("onto-fields/<int:grp>", cls.get_project_onto_fields, name="onto-fields"),
            ppath("onto-definition/<int:grp>", OntoDefinition.as_view(), name="onto-definition"),
            ppath(
                "onto-group-ontologies/<int:grp>", OntoDefinition.method_view("group_onto"),
                name="onto-group-ontologies"
            ),
        ])

        return ret
