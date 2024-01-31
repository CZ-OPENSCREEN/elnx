from django import forms

from django_utils.middleware import get_current_user

from .models import ProjectRole, Project
from . import forms as sx_forms


class ProjectRoleForm(forms.ModelForm):
    class Meta:
        model = ProjectRole
        fields = ("role", "user", "id")
        field_classes = {
            "user": sx_forms.ModelField,
            "organization": sx_forms.ModelField,
        }


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = (
            "id", "name", "short_name", "description", "project_parent",
            "type", "status", "financing_model", "funds", "user_groups", "access"
        )
        field_classes = {
            "funds": sx_forms.ModelMultipleField,
            "user_groups": sx_forms.ModelMultipleField,
            "project_parent": sx_forms.ModelField,
            "type": sx_forms.ModelField,
            "status": sx_forms.ModelField,
            "financing_model": sx_forms.ModelField,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f, r in [
            ("funds", False), ("type", True),
            ("financing_model", True), ("status", True),
            ("user_groups", True)
        ]:
            if f in self.fields:
                self.fields[f].required = r

        if "user_groups" in self.fields:
            user = get_current_user()
            ugs = self.fields["user_groups"]
            ugs.queryset = user.user_groups.all()
            self.initial["user_groups"] = user.user_groups.all()
