from django import forms
# from django.utils.text import slugify

from .models import ProjectRole, Project, ProjectToGroup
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


def get_project_form(fields: list[str]):
    meta = type(
        "Meta",
        (),
        {
            "model": Project,
            "fields": fields,
            "field_classes": {
                "funds": sx_forms.ModelMultipleField,
                "user_groups": sx_forms.ModelMultipleField,
                "project_parent": sx_forms.ModelField,
                "type": sx_forms.ModelField,
                "status": sx_forms.ModelField,
                "financing_model": sx_forms.ModelField,
                # "metadata": MetadataField,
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

        # if not self.instance.pk:
            # user = get_current_user()
            # if "user_groups" in self.fields:
            #     ugs = self.fields["user_groups"]
            #     ugs.queryset = user.user_groups.all()
            # self.initial["user_groups"] = user.user_groups.all()
        # if self.instance.pk:
        #     # mg = None
        #     try:

        #         mg = ProjectToGroup.objects.values_list(
        #             "usergroup_id", flat=True
        #         ).get(project=self.instance, main=True)
        #         # self.instance.user_groups.values_list("usergroup_id", flat=True).get(main=True)
        #         # self.initial["main_group"] = mg
        #     except ProjectToGroup.DoesNotExist:
        #         pass

    # def save_m2m(self):
    #     super(self.__class__, self)._save_m2m()
    #     mg = self.cleaned_data.get("main_group")
    #     if mg:
    #         pgs = ProjectToGroup.objects.filter(project=self.instance)
    #         pgs.update(main=False)
    #         for pg in pgs:
    #             if mg == pg.usergroup_id:
    #                 pg.main = True
    #                 pg.save()

    body = {
        "Meta": meta,
        "parameter_field": "project",
        # "main_group": forms.IntegerField(),
        "confirm_access": forms.BooleanField(required=False, widget=forms.HiddenInput),
        "__init__": init,
        # "_save_m2m": save_m2m,
    }

    return type(
        "ProjectForm",
        (forms.ModelForm, ),
        body
    )
