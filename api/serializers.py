# import collections
import os

from django.contrib.auth import get_user_model
from django.db.models import ForeignKey

from rest_framework import serializers
from rest_framework.exceptions import ValidationError

from ontology.models import Oclass
from ontology import utils

from screenx.models import Attachment, Organization
# from sxassay.models import (
#     Project, Experiment, ExperimentStage, ProjectStatus, ProjectType,
#     FinancingModel, Fund, ProjectRole, ExternalID,
#     ExperimentParameter, ExperimentParameterType, ExperimentType
# )
from sxassay import models as assaym
# from sxcm.models import Plate, Sample, Solvent, Source, Structure, PlateSample
from sxcm import models as cmm

from .mixins import BaseNestedModelSerializer

User = get_user_model()


class AttachmentMixin:
    attachments = serializers.SerializerMethodField()

    def get_attachments(self, obj):
        return AttachmentSerializer(Attachment.get_attachments(obj), many=True).data


class ScreenXSerializer(BaseNestedModelSerializer):

    class Meta:
        exclude = []
        read_only_fields = ["_label"]
        foreing_keys = []
        many_foreing_keys = []
        only_for_delete = []
        nested_fields = []

    pk = serializers.IntegerField()
    _label = serializers.CharField(source='__str__', read_only=True)

    def __init__(self, queryset=None, *args, allowed=None, include=None, exclude=None, **kwargs):
        super().__init__(queryset, *args, **kwargs)
        all_fields = set(self.fields.keys())
        model_fks = set()
        for field in self.Meta.model._meta.get_fields():
            if isinstance(field, ForeignKey):
                model_fks.add(field.name)

        self.select_related = []

        if allowed:
            all_fields = set(allowed)
        else:
            include = include or set()
            for k, v in self.fields.items():
                if isinstance(v, serializers.BaseSerializer):
                    if k in model_fks and "fks" in include:
                        continue
                    else:
                        all_fields.remove(k)
            # if "fks" not in include:
            #     # by default remove all nested Foreign keys
            # else:
            #     include.remove("fks")

            # also remove all SerializerMethodFields
            for k, v in self.fields.items():
                if isinstance(v, serializers.SerializerMethodField):
                    all_fields.remove(k)

            if include:
                all_fields |= set(include)
            if exclude:
                all_fields -= set(exclude)

        for fn in all_fields:
            if fn in self.fields:
                field = self.fields[fn]
                if isinstance(field, serializers.Serializer) and fn in model_fks:
                    self.select_related.append(fn)

        for fn in list(self.fields.keys()):
            if fn not in all_fields:
                del self.fields[fn]
        # if self.Meta.model is assaym.Project:
        #     if "experiments" in self.fields:
        #         print("yo")
        #         print(type(self.fields["experiments"]))

        #     # for k in self.fields.keys():
        #     #     print(k)


    @classmethod
    def many_init(cls, *args, **kwargs):
        ret = super().many_init(*args, **kwargs)
        sr = getattr(ret.child, "select_related", None)
        if sr is not None and ret.instance:
            ret.instance = ret.instance.select_related(*sr)
        return ret

    def prepare_validation_with_fks(self, validated_data):
        initials = self.get_initial()

        for key in self.Meta.foreing_keys:
            in_data = initials.get(key, None)
            if in_data is not None and "id" in in_data:
                validated_data[f"{key}_id"] = in_data.get("id", None)
            else:
                raise ValidationError(f"Foreign model {key} must have 'id' in dictionary.")
        return validated_data

    def update_many_to_many(self, instance):
        initials = self.get_initial()
        for key in self.Meta.many_foreing_keys:
            in_data = initials.get(key, [])
            remote_objects = []
            serializer = self.fields[key]
            field, direct = self._get_related_field(serializer)
            remote_model = field.remote_field.model
            for d in in_data:
                if "id" in d:
                    remote_objects.append(remote_model.objects.get(pk=d["id"]))
                else:
                    raise ValidationError(f"Foreign model {key} must have 'id' in dictionary.")
            m2m_manager = getattr(instance, field.name)
            m2m_manager.set(remote_objects)
        return instance

    def create(self, validated_data):
        rel, rel_in = self._extract_relations(validated_data)
        self.prepare_validation_with_fks(validated_data)
        instance = super().create(validated_data)
        self.update_many_to_many(instance)
        self.update_or_create_reverse_relations(
            instance,
            {key: value for key, value in rel_in.items() if key in self.Meta.nested_fields}
        )
        instance.refresh_from_db()
        return instance

    def update(self, instance, validated_data):
        rel, rel_in = self._extract_relations(validated_data)
        self.prepare_validation_with_fks(validated_data)
        super().update(instance, validated_data)
        self.update_many_to_many(instance)
        self.update_or_create_reverse_relations(
            instance,
            {key: value for key, value in rel_in.items() if key in self.Meta.nested_fields}
        )
        self.delete_reverse_relations_if_need(
            instance,
            {
                key: value for key, value
                in rel_in.items()
                if key in self.Meta.nested_fields + self.Meta.only_for_delete
            }
        )
        if "attachments" in self.initial_data and "attachments" in self.fields.keys():
            atts = Attachment.get_attachments(instance)
            res_atts = self.initial_data["attachments"]
            res_atts_ids = {att["id"] for att in res_atts}
            for att in atts:
                if att.id not in res_atts_ids:
                    att.delete()
        instance.refresh_from_db()
        return instance


class UserSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = User
        # extend = [
        #     'username', 'email', 'fullname', 'first_name', 'last_name',
        #     'is_active', 'is_staff', 'is_superuser', 'is_supervisor',
        #     'last_login', 'date_joined'
        # ]
        # default_fields = [*ScreenXSerializer.Meta.default_fields, *extend]

        # fields = [*ScreenXSerializer.Meta.fields, *extend, 'organizations']

        read_only_fields = [
            *ScreenXSerializer.Meta.read_only_fields,
            'username', 'email', 'fullname', 'first_name', 'last_name',
            'is_active', 'is_staff', 'is_superuser', 'is_supervisor',
            'last_login', 'date_joined', 'organizations'
        ]


class OrganizationSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = Organization
        # default_fields = [*ScreenXSerializer.Meta.default_fields, 'name']
        # fields = [*ScreenXSerializer.Meta.fields, 'name']


class FinancingModelSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.FinancingModel
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "name", "description"]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "description"]


class FundSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.Fund
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "type", "code", "url"]
        # fields = [*ScreenXSerializer.Meta.fields, "type", "code", "url"]


class ExternalIDSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ExternalID
        # default_fields = [*ScreenXSerializer.Meta.default_fields, 'eid', 'type', 'url']
        # fields = [*ScreenXSerializer.Meta.fields, 'eid', 'type', 'url']


class ProjectRoleSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ProjectRole
        foreing_keys = [*ScreenXSerializer.Meta.foreing_keys, "user", "organization"]
        # default_fields = [*ScreenXSerializer.Meta.default_fields, 'role', 'user', 'organization']
        # fields = [*ScreenXSerializer.Meta.fields, 'role', 'user', 'organization']

    organization = OrganizationSerializer()
    user = UserSerializer()


class ProjectTypeSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ProjectType
        # default_fields = [
        #     *ScreenXSerializer.Meta.default_fields, "name", "description", "prefix"
        # ]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "description", "prefix"]


class ProjectStatusSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ProjectStatus
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "name", "description"]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "description"]


class ExperimentParameterSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ExperimentParameter
        # default_fields = [
        #     *ScreenXSerializer.Meta.default_fields, "name", "ontology", "iri", "label"
        # ]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "ontology", "iri", "label"]


class ExperimentStageSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ExperimentStage
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "name", "description"]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "description"]


class ExperimentTypeSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ExperimentType
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "name", "abbreviation"]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "abbreviation"]


class TimestampSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "created", "modified"]
        # fields = [*ScreenXSerializer.Meta.fields, "created", "modified"]
        read_only_fields = [*ScreenXSerializer.Meta.read_only_fields, "created", "modified"]


class AttachmentSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        # default_fields = [
        #     *ScreenXSerializer.Meta.default_fields, "type", "object_id",
        #     "objecttype", "filename", "file"
        # ]
        # fields = [
        #     *ScreenXSerializer.Meta.fields, "type", "object_id", "objecttype", "filename", "file"
        # ]
        read_only_fields = [*ScreenXSerializer.Meta.read_only_fields, "filename"]
        model = Attachment

    filename = serializers.SerializerMethodField()

    def get_filename(self, obj):
        return os.path.split(obj.file.name)[1]


class ExperimentSerializerBase(TimestampSerializer):

    class Meta(TimestampSerializer.Meta):
        model = assaym.Experiment
        # default_fields = [
        #     *TimestampSerializer.Meta.default_fields, "name", "screeners", "attachments",
        #     "detail_url", "stage", "parameters", "type", "description", "summary"
        # ]
        # fields = [
        #     *TimestampSerializer.Meta.fields, "name", "screeners", "attachments", "detail_url",
        #     "stage", "parameters", "type", "description", "summary"
        # ]
        foreing_keys = [*TimestampSerializer.Meta.foreing_keys, "stage", "type"]
        many_foreing_keys = [*TimestampSerializer.Meta.many_foreing_keys, "screeners"]
        nested_fields = [*TimestampSerializer.Meta.nested_fields, "parameters"]

    screeners = UserSerializer(many=True)
    attachments = serializers.SerializerMethodField()
    summary = serializers.SerializerMethodField()
    stage = ExperimentStageSerializer()
    parameters = ExperimentParameterSerializer(many=True)
    type = ExperimentTypeSerializer()

    def get_summary(self, obj):
        return {
            "plates": obj.experimentplate_set.count(),
        }

    def get_attachments(self, obj):
        return AttachmentSerializer(Attachment.get_attachments(obj), many=True).data


class ProjectSerializer(TimestampSerializer):
    class Meta(TimestampSerializer.Meta):
        model = assaym.Project
        # extend = [
        #     "name", "description", "status", "public", "type",
        #     "detail_url"
        # ]
        # default_fields = [
        #     *TimestampSerializer.Meta.default_fields,
        #     *extend
        # ]
        # fields = [
        #     *TimestampSerializer.Meta.fields,
        #     *extend,
        #     "financing_model", "external_ids", "funds", "experiments",
        #     "supervisors", "screeners", "collaborations", "attachments",
        # ]
        foreing_keys = [
            *TimestampSerializer.Meta.foreing_keys, "type", "status", "financing_model"
        ]
        many_foreing_keys = [
            *TimestampSerializer.Meta.many_foreing_keys, "supervisors", "screeners"
        ]
        nested_fields = [
            *TimestampSerializer.Meta.nested_fields, "external_ids", "funds", "collaborations"
        ]

    type = ProjectTypeSerializer()
    status = ProjectStatusSerializer()
    experiments = ExperimentSerializerBase(
        many=True, source="experiment_set", read_only=True,
        include=("screeners", "attachments", "summary", "stage", "parameters", "type")
    )
    supervisors = UserSerializer(many=True)
    screeners = UserSerializer(many=True)
    financing_model = FinancingModelSerializer()
    external_ids = ExternalIDSerializer(many=True)
    funds = FundSerializer(many=True)
    collaborations = ProjectRoleSerializer(many=True, source="projectrole_set")
    attachments = serializers.SerializerMethodField()
    detail_url = serializers.CharField()

    def create(self, validated_data):
        res = super().create(validated_data)
        return res

    def update(self, instance, validated_data):
        instance = super().update(instance, validated_data)
        return instance

    def save(self, **kwargs):
        return super().save(**kwargs)

    def get_attachments(self, obj):
        return AttachmentSerializer(Attachment.get_attachments(obj), many=True).data


class ExperimentSerializer(ExperimentSerializerBase):
    class Meta(ExperimentSerializerBase.Meta):
        # fields = [*ExperimentSerializerBase.Meta.fields, "project"]
        foreing_keys = [*ExperimentSerializerBase.Meta.foreing_keys, "project"]

    detail_url = serializers.CharField()

    project = ProjectSerializer(
        exclude=("experiments", "funds", "external_ids", "status", "financing_model")
    )


# class PlateSerializer(TimestampSerializer):
#     class Meta(TimestampSerializer.Meta):
#         model = cmm.Plate


class SourceSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = cmm.Source
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "name"]
        # fields = [*ScreenXSerializer.Meta.fields, "name"]


class SolventSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = cmm.Solvent
        # default_fields = [*ScreenXSerializer.Meta.default_fields, "name"]
        # fields = [*ScreenXSerializer.Meta.fields, "name"]


class StructureSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = cmm.Structure
        # default_fields = [
        #     *ScreenXSerializer.Meta.default_fields, "inchi", "inchikey", "smiles", "mol"
        # ]
        # fields = [*ScreenXSerializer.Meta.fields, "inchi", "inchikey", "smiles", "mol"]


class ExperimentParameterTypeSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = assaym.ExperimentParameterType
        # default_fields = [
        #     *ScreenXSerializer.Meta.default_fields, "name", "status", "many", "roots"
        # ]
        # fields = [*ScreenXSerializer.Meta.fields, "name", "status", "many", "roots"]

    roots = serializers.SerializerMethodField()

    def get_roots(self, obj):
        roots = []
        for cid in obj.roots:
            r = Oclass.objects.get(cid=cid)
            roots.append({
                "iri": r.iri,
                "cid": r.cid,
                "ontology": r.ontology,
                **utils.get_node(r.ontology, r.iri)}
            )
        return roots
