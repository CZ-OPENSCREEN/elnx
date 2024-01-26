from django import forms

from .base import EditViewBase
from .models import Project, ExternalID, ProjectRole
from .forms_edit import ProjectForm, ProjectRoleForm
from .forms import ScreenxSerializer, ObjectInlineFormSet
from .models import Attachment


class ProjectEdit(EditViewBase):
    model = Project
    form = ProjectForm
    # eid_form = forms.modelformset_factory(models.ExternalID, fields="__all__")
    eid_form = forms.inlineformset_factory(
        Project,
        ExternalID,
        fields="__all__",
        formset=ObjectInlineFormSet,
        extra=1,
    )
    roles_form = forms.inlineformset_factory(
        Project,
        ProjectRole,
        form=ProjectRoleForm,
        formset=ObjectInlineFormSet,
        extra=1,
    )
    app_namespace = "projects"
    template_component = True
    # bundle = "edit_project"

    def init_data(self):
        ret = super().init_data()
        ret.update({
            "rolesForm": ScreenxSerializer(
                self.roles_form(instance=self.object)
            ).get_result(),
            "eidForm": ScreenxSerializer(
                self.eid_form(instance=self.object)
            ).get_result(),
        })
        return ret

    @property
    def form_initial(self):
        if self.parent_project:
            pp = self.parent_project
            return {
                "project_parent": pp.pk,
                "type": pp.type,
                "financing_model": pp.financing_model
            }

    def get_object(self, pk):
        super().get_object(pk)
        pid = self.request.GET.get("parent_project")
        if pid:
            try:
                self.parent_project = Project.objects.get(pk=pid)
            except Project.DoesNotExist:
                self.parent_project = None
        else:
            self.parent_project = None

    def validate_form(self, form):
        res = super().validate_form(form)
        # self.eids = self.eid_form(self.request.POST, prefix="eid")
        self.eids = self.eid_form(self.request.POST, instance=self.object)
        self.roles = self.roles_form(self.request.POST, instance=self.object)
        return all([
            res, self.roles.is_valid(), self.eids.is_valid()
        ])

    def form_invalid(self, form):
        res = super().form_invalid(form)
        res["roles_form"] = ScreenxSerializer(self.roles).get_result()
        res["eid_form"] = ScreenxSerializer(self.eids).get_result()
        return res

    def form_valid(self, form):
        if not form.instance.pk and not form.instance.created_by:
            form.instance.created_by = self.request.user
        obj = form.save()
        for f in self.request.FILES.getlist("attachments"):
            Attachment.add_attachment(obj, f)
        self.roles.instance = obj
        self.roles.save()

        self.eids.instance = obj
        self.eids.save()

        return obj
