from drf_spectacular.utils import extend_schema_field, extend_schema
import os
from collections import defaultdict

from django.urls import reverse
from rest_framework import serializers
from django.contrib.contenttypes.models import ContentType
from django.apps import apps
from django_utils.middleware import get_current_user

from .. import models
from api.serializers import ScreenXSerializer


class UserGroupSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.UserGroup
        exclude = ["settings"]


class UserSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.User
        exclude = [
            "password", "date_joined", "is_staff", "is_superuser", "last_login",
            "ldap", "twofa", "twofa_method", "settings"
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "groups" in self.fields:
            self._prepare_groups()

    fullname = serializers.CharField(read_only=True)

    groups = serializers.SerializerMethodField()

    @extend_schema_field(UserGroupSerializer([], many=True))  # TODO: add head: bool field?
    def get_groups(self, obj: models.User):
        res = UserGroupSerializer(
            self._user2groups.get(obj.pk, []), many=True
        ).data
        for r in res:
            r["head"] = r["id"] in self._uid2gid_head[obj.pk]
        return res

    def _prepare_groups(self):
        uid2gid = defaultdict(set)
        self._uid2gid_head = defaultdict(set)
        for uid, gid, h in models.User.user_groups.through.objects.filter(
            user_id__in=self.instance_ids
        ).values_list("user_id", "usergroup_id", "head"):
            uid2gid[uid].add(gid)
            if h:
                self._uid2gid_head[uid].add(gid)
        groups = {
            g.pk: g for g
            in models.UserGroup.objects.filter(user__in=uid2gid.keys())
        }

        self._user2groups = {
            uid: [groups[gid] for gid in gids]
            for uid, gids in uid2gid.items()
        }


class OrganizationSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Organization
        # default_fields = [*ScreenXSerializer.Meta.default_fields, 'name']
        # fields = [*ScreenXSerializer.Meta.fields, 'name']


class EventSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Event


class EventMixin(serializers.Serializer):
    events = serializers.SerializerMethodField(help_text="List of experiment events (i.e. when it was performed)")

    def _prepare_events(self):
        res = defaultdict(list)
        for evt in models.Event.objects.filter(
            object_id__in=self.instance_ids,
            objecttype=ContentType.objects.get_for_model(self.Meta.model)
        ).order_by("start", "end"):
            res[evt.object_id].append(evt)
        self._events_cache = res

    @extend_schema_field(EventSerializer)
    def get_events(self, obj):
        if hasattr(self, "_events_cache"):
            evts = self._events_cache[obj.pk]
        else:
            evts = models.Event.get_events(obj)
        return EventSerializer(
            evts, many=True
        ).data


class AttachmentSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Attachment
        exclude = ["file"]

    filename = serializers.SerializerMethodField()  # TODO: remove?

    def get_filename(self, obj: models.Attachment) -> str:
        return obj.name

    url = serializers.SerializerMethodField(help_text="URL where file can be downloaded")

    def get_url(self, obj: models.Attachment) -> str:
        return reverse("get-attachment", args=(obj.pk, ))


class RelatedAttachmentSerializer(AttachmentSerializer):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, include=("url", "filename",), exclude=("file", "object_id", "objecttype"))


class AttachmentMixin(serializers.Serializer):
    attachments = serializers.SerializerMethodField(help_text="List of files attached to this object")

    @extend_schema_field(RelatedAttachmentSerializer)
    def get_attachments(self, obj):
        return RelatedAttachmentSerializer(
            models.Attachment.get_attachments(obj),
            many=True
        ).data

    def update(self, instance, validated_data):
        super().update(instance, validated_data)

        attachments = set(a["id"] for a in self.initial_data["attachments"] if "id" in a)
        for r in models.Attachment.get_attachments(instance):
            if r.pk not in attachments:
                r.delete()

        return instance


class RoleMixin(serializers.Serializer):  # TODO: inline, probably impossible to document
    """!!! Important: class inheriting this mixin must specify attributes:
    @roles_model: Model class of Roles model
    @roles_field: str - name of the field in connector class that connects to your model
    @roles_serializer: Serializer for roles class

    also add _prepare_roles() to __init__ if needed
     """

    roles = serializers.SerializerMethodField()

    def _prepare_roles(self):
        res = defaultdict(list)
        if self.instance_ids:
            for role in self.roles_model.objects.filter(
                **{f"{self.roles_field}_id__in": self.instance_ids},
            ).select_related("user", "organization"):
                res[getattr(role, f"{self.roles_field}_id")].append(role)
        self._roles_cache = res

    def get_roles(self, obj):
        return self.roles_serializer(
            self._roles_cache[obj.pk], many=True, exclude=[self.roles_field],
            include=["user", "organization"]
        ).data


class ManufacturerSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Manufacturer


class FinancingModelSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.FinancingModel
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "name", "description"]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "description"]


class FundSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Fund


class ExternalIDSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.ExternalID


class ProjectRoleSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.ProjectRole

    organization = OrganizationSerializer(foreign=True)
    user = UserSerializer(foreign=True)


class ProjectTypeSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.ProjectType


class ProjectStatusSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.ProjectStatus


class ProjectParameterSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.ProjectParameter


class ProjectParameterTypeSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.ProjectParameterTypes


class ProjectSerializerBase(AttachmentMixin, ScreenXSerializer, RoleMixin):
    class Meta(ScreenXSerializer.Meta):
        model = models.Project

    roles_model = models.ProjectRole
    roles_field = "project"
    roles_serializer = ProjectRoleSerializer

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "experiments" in self.fields:
            self._prepare_experiments()
        if "roles" in self.fields:
            self._prepare_roles()
        # if "collections" in self.fields:
        #     self._prepare_collections()
        # if "notebook" in self.fields:
        #     self._prepare_notebook()
        if "user_groups" in self.fields:
            self._prepare_user_groups()

    type = ProjectTypeSerializer(foreign=True)
    status = ProjectStatusSerializer(foreign=True)
    # experiments = ExperimentSerializerBase(
    #     many=True, source="experiment_set", read_only=True,
    #     include=(
    #         # "summary",    #         "roles", "attachments",

    #         "stage", "parameters", "type", "detail_url"
    #     )
    # )
    experiments = serializers.SerializerMethodField()
    # collections = serializers.SerializerMethodField()
    # notebook = serializers.SerializerMethodField()
    user_groups = serializers.SerializerMethodField()
    created_by = UserSerializer()
    user_can_edit = serializers.SerializerMethodField()

    # experiments_summary = serializers.SerializerMethodField()

    parameters = ProjectParameterSerializer(many=True, exclude=["project"], include=[])
    parameter_types = serializers.SerializerMethodField()

    @extend_schema_field(ProjectParameterTypeSerializer([], many=True))
    def get_parameter_types(self, obj: models.Project):
        main_grps = models.ProjectToGroup.objects.filter(
            main=True, project=obj
        ).values_list("usergroup_id")
        main_grp = None
        if len(main_grps):
            main_grp = main_grps[0]
        if main_grp:
            return ProjectParameterTypeSerializer(
                models.ProjectParameterTypes.objects.filter(usergroup=main_grp),
                many=True
            ).data
        return None

    # def get_experiments_summary(self, obj):
    #     if apps.is_installed("sxassay"):
    #         from sxassay.api.serializers import ExperimentSerializerBase
    #         ret = ExperimentSerializerBase(
    #             obj.experiment_set.all(),
    #             many=True, read_only=True,
    #             include=("summary", "hit_count")
    #         ).data
    #         return ret
    #     return []
    financing_model = FinancingModelSerializer(foreign=True)
    external_ids = ExternalIDSerializer(many=True, source="externalid_set")
    funds = FundSerializer(many=True)
    # roles = ProjectRoleSerializer(
    #     many=True, source="projectrole_set", exclude=["project"],
    #     include=["user", "organization"]
    # )
    detail_url = serializers.CharField(read_only=True)
    api_url = serializers.CharField(read_only=True)
    project_parent_id = serializers.CharField()

    # def _prepare_collections(self):
    #     if apps.is_installed("sxnotebook"):
    #         from sxnotebook.api.serializers import CollectionSerializer
    #         from sxnotebook.models import Collection

    #         collections = CollectionSerializer(
    #             Collection.objects.filter(
    #                 project_id__in=self.instance_ids, parent=None
    #             ), many=True
    #         ).data
    #         self._project2collections = utils.group_by(collections, "project")

    # def _prepare_notebook(self):
    #     if apps.is_installed("sxnotebook"):
    #         from sxnotebook.models import RecordVersion

    #         records = RecordVersion.objects.filter(
    #             record__project_id__in=self.instance_ids, latest=True
    #         ).order_by("-created").values(
    #             "record__project_id", "created", "signed_time", "record__collection_id"
    #         )

    #         self._project2records = utils.group_by(records, "record__project_id")

    #         # records = Record.objects.filter(
    #         #     project_id__in=self.instance_ids
    #         # ).values("project_id")
    #         # self._project2records = {
    #         #     pk: len(rs) for pk, rs in utils.group_by(records, "project_id").items()
    #         # }

    def _prepare_experiments(self):
        res = defaultdict(list)
        if apps.is_installed("sxassay"):
            from sxassay.models import Experiment
            for exp in Experiment.objects.filter(
                project__in=self.instance_ids
            ).exclude(hierarchy_parent_set__name="multiassay").select_related():
                res[exp.project_id].append(exp)
        self._experiments = res

    def _prepare_user_groups(self):
        res = defaultdict(list)
        for p2g in models.Project.user_groups.through.objects.filter(
            project_id__in=self.instance_ids
        ).select_related("usergroup"):
            res[p2g.project_id].append(p2g.usergroup)
        self._user_groups = res

    def get_user_can_edit(self, obj: models.Project) -> bool:
        user = get_current_user()
        if user.is_superuser:
            return True
        if obj.created_by_id and user.pk == obj.created_by_id:
            return True
        rc = getattr(self, "_roles_cache", None)
        if rc:
            PR = models.ProjectRole.Roles
            for role in rc[obj.pk]:
                if (
                    role.user_id == user.pk
                    and PR(role.role) in (PR.supervisor, PR.owner)
                ):
                    return True
        ugc = getattr(self, "_user_groups", None)
        if not user.is_anonymous and ugc:
            if not hasattr(user, "_user_groups"):
                ugs = {}
                for ug, head in models.UserToGroup.objects.filter(
                    user=user
                ).values_list("usergroup__pk", "head"):
                    ugs[ug] = head
                user._user_groups = ugs
            for ug in ugc[obj.pk]:
                if user._user_groups.get(ug.pk, False):
                    return True
        return False

    @extend_schema_field(UserGroupSerializer([], many=True))
    def get_user_groups(self, obj: models.Project):
        return UserGroupSerializer(self._user_groups[obj.pk], many=True).data

    # def get_collections(self, obj):
    #     return self._project2collections.get(obj.pk) or []

    # def get_notebook(self, obj):
    #     if not apps.is_installed("sxnotebook"):
    #         return None
    #     res = {
    #         "url": reverse("notebook:project", args=(obj.pk, )),
    #         "records": 0,
    #         "collections": 0,
    #         "modified": False,
    #         "signed": False,
    #     }
    #     recs = self._project2records.get(obj.pk, False)

    #     if recs:
    #         signed = [x["signed_time"] for x in recs if x["signed_time"] is not None]
    #         collections = utils.setify(recs, "record__collection_id")

    #         if len(signed):
    #             signed.sort(reverse=True)
    #             signed = signed[0]
    #         else:
    #             signed = False

    #         res.update({
    #             "records": len(recs),
    #             "modified": recs[0]["created"],
    #             "signed": signed,
    #             "collections": len([x for x in collections if x is not None])
    #         })

    #     return res

    def get_experiments(self, obj: models.Project):  # TODO: type
        if apps.is_installed("sxassay"):
            from sxassay.api.serializers import ExperimentSerializerBase
            return ExperimentSerializerBase(
                self._experiments[obj.pk], many=True,
                include=(
                    "roles", "attachments", "stage", "parameters", "type", "detail_url", "status"
                )
            ).data
        else:
            return []


class ProjectSerializer(ProjectSerializerBase):
    class Meta(ProjectSerializerBase.Meta):
        pass

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "children" in self.fields:
            self._prepare_children()

    def _prepare_children(self):
        res = defaultdict(list)
        for p in self.Meta.model.objects.filter(project_parent__in=self.instance_ids):
            res[p.project_parent_id].append(p)
        self._children_cache = res

    # children = ProjectSerializerBase(many=True, source="project_set")
    children = serializers.SerializerMethodField(help_text="Child projects")

    @extend_schema_field(ProjectSerializerBase([], many=True))
    def get_children(self, obj: models.Project):
        return ProjectSerializerBase(self._children_cache[obj.pk], many=True).data

    project_parent = ProjectSerializerBase(
        allowed=("pk", "id", "name", "detail_url", "api_url", "_label"),
        allow_null=True, foreign=True
    )
    # samples = SampleToProjectSerializer(
    #     source="sampletoproject_set", many=True, include=("sample",)
    # )

class ContentTypeSerializer(ScreenXSerializer):
    # _label = serializers.SerializerMethodField()
        #(serializers.CharField(source='model'))

    class Meta:
        model = ContentType
        fields = ['id', 'pk', '_label', '_natural_key', 'app_label', 'model']

    # def get__label(self, obj):
    #     return f"{obj.model.title()} ({apps.get_app_config(obj.app_label).verbose_name})"
