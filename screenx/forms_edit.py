import json
import re

from django import forms
# from django.utils.text import slugify
from django.utils import timezone

from django_utils.middleware import get_current_user

from ontology.forms import OntologyModelForm, OntologyField

from .models import ProjectRole, Project, ProjectParameterTypes, ProjectParameter, ProjectToGroup
from . import forms as sx_forms


class ProjectRoleForm(forms.ModelForm):
    class Meta:
        model = ProjectRole
        fields = ("role", "user", "id")
        field_classes = {
            "user": sx_forms.ModelField,
            "organization": sx_forms.ModelField,
        }


# class ProjectForm(forms.ModelForm):
#     class Meta:
#         model = Project
#         fields = (
#             "id", "name", "short_name", "description", "project_parent",
#             "type", "status", "financing_model", "funds", "user_groups", "access"
#         )
#         field_classes = {
#             "funds": sx_forms.ModelMultipleField,
#             "user_groups": sx_forms.ModelMultipleField,
#             "project_parent": sx_forms.ModelField,
#             "type": sx_forms.ModelField,
#             "status": sx_forms.ModelField,
#             "financing_model": sx_forms.ModelField,
#         }

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)
#         for f, r in [
#             ("funds", False), ("type", True),
#             ("financing_model", True), ("status", True),
#             ("user_groups", True)
#         ]:
#             if f in self.fields:
#                 self.fields[f].required = r

#         if "user_groups" in self.fields:
#             user = get_current_user()
#             ugs = self.fields["user_groups"]
#             ugs.queryset = user.user_groups.all()
#             self.initial["user_groups"] = user.user_groups.all()


def get_project_form(usergroup=None, fields=None):
    param_fields = []
    if usergroup:
        param_fields = ProjectParameterTypes.objects.filter(
            usergroup=usergroup, deleted__isnull=True
        ).order_by("num")
    prefix = OntologyModelForm.parameter_prefix

    meta = type(
        "Meta",
        (),
        {
            "model": Project,
            "fields": fields or [],
            "field_classes": {
                "funds": sx_forms.ModelMultipleField,
                "user_groups": sx_forms.ModelMultipleField,
                "project_parent": sx_forms.ModelField,
                "type": sx_forms.ModelField,
                "status": sx_forms.ModelField,
                "financing_model": sx_forms.ModelField,
            },
        }
    )

    def init(self, *args, **kwargs):
        super(self.__class__, self).__init__(*args, **kwargs)
        for f, r in [
            ("funds", False), ("type", True),
            ("financing_model", True), ("status", True),
            ("user_groups", True)
        ]:
            if f in self.fields:
                self.fields[f].required = r

        if not self.instance.pk:
            if "user_groups" in self.fields:
                user = get_current_user()
                ugs = self.fields["user_groups"]
                ugs.queryset = user.user_groups.all()
                self.initial["user_groups"] = user.user_groups.all()
        else:
            # mg = None
            try:

                mg = ProjectToGroup.objects.values_list(
                    "usergroup_id", flat=True
                ).get(project=self.instance, main=True)
                # self.instance.user_groups.values_list("usergroup_id", flat=True).get(main=True)
                self.initial["main_group"] = mg
            except ProjectToGroup.DoesNotExist:
                pass

    def save_m2m(self):
        super(self.__class__, self)._save_m2m()
        mg = self.cleaned_data.get("main_group")
        if mg:
            pgs = ProjectToGroup.objects.filter(project=self.instance)
            pgs.update(main=False)
            for pg in pgs:
                if mg == pg.usergroup_id:
                    pg.main = True
                    pg.save()

    body = {
        "Meta": meta,
        "parameter_model": ProjectParameter,
        "parameter_field": "project",
        "main_group": forms.IntegerField(),
        "__init__": init,
        "_save_m2m": save_m2m,
    }
    param_stats = ProjectParameterTypes.Statuses
    for pt in param_fields:
        body[f"{prefix}{pt.name}"] = OntologyField(
            pt.ontology,
            name=pt.name,
            label=pt.label.capitalize() if pt.label else pt.name.capitalize(),
            max_values=None if pt.many else 1,
            required=param_stats(pt.status) is param_stats.REQUIRED,
            subset=pt.subset,
            group=pt.group,
            service=pt.service,
            children_of=pt.children_of,
        )

    return type(
        "ProjectForm",
        (OntologyModelForm, ),
        body
    )


class ArrayField(forms.CharField):

    def __init__(self, *args, base_field, **kwargs):
        super().__init__(*args, **kwargs)

    # def prepare_value(self, value):
    #     print(value, "pv")
    #     return json.dumps(value or [])

    def to_python(self, value):
        return json.loads(value or "[]")

    def serialize_value(self, value):
        return json.dumps(value or [])

    def has_changed(self, initial, data):
        if self.disabled:
            return False
        initial = initial or []
        data = self.to_python(data)
        return initial != data


class ProjectOntoForm(forms.ModelForm):
    class Meta:
        model = ProjectParameterTypes
        fields = [
            "id", "label", "status", "many", "ontology",
            "children_of", "num", "service", "removed",
        ]
        field_classes = {
            "ontology": ArrayField,
            "children_of": ArrayField,
        }

    removed = forms.BooleanField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.setdefault("service", "ols")
        self.initial.setdefault("removed", self.instance.deleted is not None)

    def has_changed(self):
        if not bool(self.changed_data):
            return False
        elif not self.instance.pk:
            return set(self.changed_data) - {"num", "name"}
        return True

    def clean_removed(self):
        val = self.cleaned_data.get("removed")
        if val:
            self.instance.deleted = timezone.now()
        return val

    # def clean_name(self):
    #     val = self.cleaned_data["label"]

    #     if val is not None:
    #         if re.match(r"^\d.*", val):
    #             self.add_error("label", "Name must not start with number")
    #         # elif not re.match("^[a-z0-9_]+$", val):
    #         #     self.add_error("name", "Please use only characters a-z, 0-9 and _")
    #     return slugify(val).replace("-", "_").lower()


class ProjectOntologyFormSet(sx_forms.ObjectInlineFormSet):

    # def __init__(self, *args, **kwargs):
    #     vals = ProjectParameterTypes.objects.filter(
    #         usergroup=kwargs["instance"]
    #     ).values_list("deleted", flat=True)
    #     init = kwargs.get("initial") or {}
    #     init = [{"removed": x is not None} for x in vals]
    #     kwargs["initial"] = init
    #     super().__init__(*args, **kwargs)

    def clean(self):
        # vals = set()
        mnum = 1
        for form in self.forms:
            if not form.instance.pk and not form.has_changed():
                continue
            name = form.instance.name
            if name:
                name_num = re.match(r".*?(\d+)$", name)
                if name_num:
                    n = int(name_num.group(1))
                    if n > mnum:
                        mnum = n + 1
        for form in self.forms:
            if not form.instance.name:
                form.instance.name = f"parameter_{mnum}"
                mnum += 1
            # if val in vals:
            #     form.add_error("label", "Duplicated name")
            # vals.add(val)

    def get_queryset(self):
        return super().get_queryset().filter(deleted__isnull=True).order_by("num")
