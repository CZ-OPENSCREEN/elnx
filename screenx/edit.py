import json
import logging

from django import forms
from django.conf import settings
from django.db import models, transaction
from django.http import Http404, JsonResponse, HttpResponseNotAllowed
from django.core.exceptions import PermissionDenied
from django.urls import reverse

from sxmetadata.edit import MetadataEditBase
# from django.contrib.messages import success

from .base import EditViewBase, ScreenxView
from .models import (
    Project, ExternalID, ProjectRole, ProjectToGroup, ProjectParameterTypes,
    Attachment, UserGroup, UserToGroup, Notification
)
from .forms_edit import ProjectRoleForm, get_project_form, ProjectOntoForm, ProjectOntologyFormSet
from .forms import ScreenxSerializer, ObjectInlineFormSet
from .utils_notification import Notify

logger = logging.getLogger(__name__)


class ProjectEdit(EditViewBase, MetadataEditBase):

    form_fields = [
        "id", "name", "short_name", "description", "project_parent", "tags",
        "type", "status", "financing_model", "funds", "user_groups", "access"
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

    def init_data(self, *args, **kwargs):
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

        ret["metadata_templates"] = self.get_metadata_templates()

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
                        logger.info("Project default error: %s", e)
        if self.parent_project:
            pp = self.parent_project
            ret.update({
                "project_parent": pp.pk,
                "type": pp.type,
                "financing_model": pp.financing_model,
            })
        return ret

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.init_instance = None
        self.parent_project = None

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
                    # check if user is a head of one of the user groups that project belongs to
                    ghs = set(
                        UserToGroup.objects.filter(
                            head=True, user=user
                        ).values_list("usergroup_id", flat=True)
                    )

                    perm = len(
                        set(self.object.user_groups.all().values_list("pk", flat=True))
                        & ghs
                    ) > 0

                if not perm:
                    raise PermissionDenied()
            roles = {}
            for r in ProjectRole.objects.filter(project=self.object).select_related("user"):
                roles[r.user] = r.role

            res = {
                "status": self.object.status,
                "roles": roles
            }
            self.init_instance = res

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

        return read, write

    def post_success_return(self):
        ret = super().post_success_return()
        ret["confirm_access"] = self.confirm_access
        return ret

    def notify_created(self, obj):
        for r in self.roles.cleaned_data:
            if r:
                role = ProjectRole.Roles(r["role"])

                self.notify.add(
                    r["user"],
                    "Project.created",
                    (
                        f"New project {obj.pk}: {obj.name} was created "
                        f"with you in role of {role.label}."
                    )
                )

    def notify_changed(self, obj):
        # pu = set(self.init_instance.roles.keys())
        # cu = self.roles.cleaned_data
        pl = f"{obj.pk}: {obj.name}"
        for r in self.roles.cleaned_data:
            if r:
                msg = None
                if r.get("DELETE", False):
                    msg = f"You have been removed from project {pl}"
                elif r["user"] not in self.init_instance["roles"]:
                    rl = ProjectRole.Roles(r["role"]).label
                    msg = f"You have been added to project {pl} with role {rl}"
                elif self.init_instance["roles"][r["user"]] != r["role"]:
                    pr = ProjectRole.Roles(self.init_instance["roles"][r["user"]]).label
                    nr = ProjectRole.Roles(r["role"]).label
                    msg = f"You role in project {pl} changed {pr} -> {nr}"

                if msg:
                    self.notify.add(r["user"], "Project.role", msg)

        if obj.status != self.init_instance["status"]:
            self.notify.add(
                True,
                "Project.status",
                (
                    f"Stage of project {pl} changed {obj.status.name} "
                    f"-> {self.init_instance['status'].name}"
                )
            )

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
            if (not read or not write) and not form.cleaned_data.get("confirm_access", False):
                self.confirm_access = "read" if not read else "write"
                return form.instance
        created = form.instance.pk is None
        obj = form.save()
        for f in self.request.FILES.getlist("attachments"):
            Attachment.add_attachment(obj, f)
        self.roles.instance = obj
        self.roles.save()

        self.eids.instance = obj
        self.eids.save()
        self.saved = True

        self._process_metadata(obj, self.request.POST.getlist("metadata"))

        us = set(self.init_instance["roles"].keys() if self.init_instance else [])
        for r in self.roles.cleaned_data:
            if r:
                us.add(r["user"])
        if not created:
            us.update([
                u.user for u
                in Notification.objects.filter(
                    key=f"Project.ID-{obj.pk}", enabled=True
                ).only("user")
            ])

        me = self.request.user

        if me in us:
            us.remove(me)
        self.notify = Notify(us, self.request, obj if self.init_instance else None)
        if self.init_instance:
            self.notify_changed(obj)
        else:
            self.notify_created(obj)
        self.notify.send()

        return obj

    def success_url(self, obj):
        if getattr(self, "read_lost", False):
            return reverse(f"{self.app_namespace}:browse")
        elif getattr(self, "write_lost", False):
            return reverse(f"{self.app_namespace}:detail", args=(obj.pk, ))
        return reverse(f"{self.app_namespace}:edit", args=(obj.pk, ))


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

    def init_data(self, *args, **kwargs):
        ret = super().init_data()
        ret["group"] = {
            "id": self.group.pk,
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
                logger.warning("Ontology group save failed", exc_info=True)
                return JsonResponse({
                    "status": False,
                    "error": str(e),
                })
        else:
            return JsonResponse({
                "results": self.group.settings.get("ontologies") or [],
            })
