import json

from django import forms
from django.conf import settings
from django.db import models, transaction
from django.http import Http404, JsonResponse, HttpResponseNotAllowed
from django.core.exceptions import PermissionDenied
# from django.contrib.messages import success

from .base import EditViewBase, ScreenxView
from .models import (
    Project, ExternalID, ProjectRole, ProjectToGroup, ProjectParameterTypes,
    Attachment, UserGroup, UserToGroup
)
from .forms_edit import ProjectRoleForm, get_project_form, ProjectOntoForm, ProjectOntologyFormSet
from .forms import ScreenxSerializer, ObjectInlineFormSet


class ProjectEdit(EditViewBase):

    form_fields = [
        "id", "name", "short_name", "description", "project_parent",
        "type", "status", "financing_model", "funds", "user_groups", "access",
    ]

    @property
    def form(self):
        grp = None
        post_grp = self.request.POST.get("main_group")
        if post_grp:
            try:
                grp = UserGroup.objects.get(pk=post_grp)
            except UserGroup.DoesNotExist:
                pass
        elif self.object:
            try:
                grp = ProjectToGroup.objects.get(project=self.object, main=True).usergroup
            except ProjectToGroup.DoesNotExist:
                pass

        return get_project_form(grp, self.form_fields)

    model = Project
    # form = ProjectForm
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
        roles_initial = getattr(settings, "PROJECT_ROLES_DEFAULT", None)
        roles_initial_val = None
        if not self.object:
            if roles_initial and callable(roles_initial):
                roles_initial_val = roles_initial(self.request)
        ret.update({
            "rolesForm": ScreenxSerializer(
                self.roles_form(
                    instance=self.object,
                    initial=roles_initial_val
                )
            ).get_result(),
            "eidForm": ScreenxSerializer(
                self.eid_form(instance=self.object)
            ).get_result(),
        })
        return ret

    @property
    def form_initial(self):
        ret = {}
        project_defaults = getattr(settings, "PROJECT_DEFAULTS", None)
        if project_defaults and not self.object:
            if callable(project_defaults):
                ret.update(project_defaults(self.request))
            else:
                for k, v in project_defaults.items():
                    try:
                        f = Project._meta.get_field(k)
                        if isinstance(f, models.ForeignKey):
                            ret[k] = f.related_model.objects.get(**v)
                        else:
                            ret[k] = v
                    except KeyError as e:
                        print(f"Project default error: {e}")
        if self.parent_project:
            pp = self.parent_project
            ret.update({
                "project_parent": pp.pk,
                "type": pp.type,
                "financing_model": pp.financing_model,
            })
        return ret

    def get_object(self, pk, raise_err=True):
        super().get_object(pk, raise_err)
        if self.object:
            user = self.request.user
            perm = self.object.created_by_id == user.pk or user.is_superuser
            if not perm:
                perm = self.object.projectrole_set.filter(
                    user=user, role__in=[
                        ProjectRole.Roles.supervisor,
                        ProjectRole.Roles.owner,
                    ]
                ).count() > 0
                if not perm:
                    raise PermissionDenied()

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

    def access_check(self):
        user = self.request.user
        # rusers = {r["user"] for r in self.roles.cleaned_data if "user" in r}
        read, write = False, False
        pugs = set(self.form_instance.cleaned_data["user_groups"])
        uhgs = set([
            utg.usergroup for utg
            in user.user_groups.through.objects.filter(
                user=user, head=True
            ).select_related("usergroup")
        ])
        # ugs = user.user_groups.all()
        PA = Project.AccessChoices
        PR = ProjectRole.Roles
        obj = self.form_instance.instance
        pac = PA(obj.access)
        if pac is PA.public:
            # project is public
            read = True
        if pugs & uhgs:
            # user is head of one of project associated usergroups
            read = True
        if user.is_superuser:
            read = write = True
        if obj.created_by == user:
            read = write = True

        for frm in self.roles.forms:
            if frm.has_changed():
                if frm.cleaned_data.get("DELETE"):
                    continue
            elif not frm.instance.pk:  # i.e. empty row
                continue
            if frm.instance:
                ruser = frm.instance.user
                role = PR(frm.instance.role)
            else:
                continue
            # user directly associated with project
            if ruser == user:
                read = True
                if role in (PR.owner, PR.supervisor):
                    write = True
        if user.has_perm("screenx.view_all_projects"):
            read = True
        # if(
        #     # user doesn't have spceial vie all privilege and is not sueruser
        #     not user.has_perm("screenx.view_all_projects")
        #     # user didn't created the record
        #     # and self.instance.created_by != user
        #     # user is not directy associated with project
        #     and user not in rusers
        # ):
        #     if pac is PA.internal:
        #         # project is internal
        #         # return False
        #         read = len(pugs & ugs) > 0
        #     # else:
        #         # for internal project check if use is in project usergroups

        return read, write

    def post_success_return(self):
        ret = super().post_success_return()
        ret["confirm_access"] = self.confirm_access
        return ret

    def form_valid(self, form):
        if not form.instance.pk and not form.instance.created_by:
            form.instance.created_by = self.request.user
        self.confirm_access = False
        if form.instance.pk:
            read, write = self.access_check()
            if not read:
                self.read_lost = True
            if not write:
                self.write_lost = True
            # print(form.cleaned_data)
            if (not read or not write) and not form.cleaned_data.get("confirm_access", False):
                self.confirm_access = "read" if not read else "write"
                return form.instance
            # if not self.cleaned_data.get("confirm_access", False):

        obj = form.save()
        for f in self.request.FILES.getlist("attachments"):
            Attachment.add_attachment(obj, f)
        self.roles.instance = obj
        self.roles.save()

        self.eids.instance = obj
        self.eids.save()
        self.saved = True

        return obj


class OntoDefinition(ScreenxView):

    app = "projectOnto"

    formset = forms.inlineformset_factory(
        UserGroup,
        ProjectParameterTypes,
        formset=ProjectOntologyFormSet,
        form=ProjectOntoForm,
        extra=1,
    )

    # def get_formset(self):
    #     return self.formset(self.group)

    def init_data(self):
        ret = super().init_data()
        ret["group"] = {
            "pk": self.group.pk,
            "name": self.group.name,
        }
        ret["form"] = ScreenxSerializer(
            self.formset(instance=self.group)
        ).get_result()
        return ret

    def get_group(self, grp):
        try:
            self.group = UserGroup.objects.get(pk=grp)
            try:
                UserToGroup.objects.get(user=self.request.user, usergroup=self.group, head=True)
            except UserToGroup.DoesNotExist:
                raise PermissionDenied()

        except UserGroup.DoesNotExist:
            return Http404(f"Usergroup with ID {grp} does not exist")

    def get(self, req, grp):
        self.get_group(grp)
        return super().get(req, grp)

    @transaction.atomic
    def post(self, req, grp):
        self.get_group(grp)
        form = self.formset(req.POST, instance=self.group)
        if form.is_valid():
            form.save()
            # success(req, f"Ontology definition for group {self.group.name} updated")
            return JsonResponse({
                "status": True,
                "message": f"Ontology definition for group {self.group.name} updated",
            })
        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })

    def group_onto(self, grp):
        req = self.request
        if req.method not in ["POST", "GET"]:
            return HttpResponseNotAllowed(["POST", "GET"])
        self.get_group(grp)
        if req.method == "POST":
            try:
                ontologies = json.loads(req.POST.get("ontologies") or "[]")
                self.group.settings["ontologies"] = ontologies
                self.group.save()
                return JsonResponse({
                    "status": True,
                })
            except Exception as e:
                return JsonResponse({
                    "status": False,
                    "error": str(e),
                })
        else:
            return JsonResponse({
                "results": self.group.settings.get("ontologies") or [],
            })
