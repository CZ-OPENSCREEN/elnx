from collections import OrderedDict

from django.db.models import ForeignKey

from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.fields import SkipField
from rest_framework.relations import PKOnlyObject

from .mixins import BaseNestedModelSerializer


from screenx.models import Attachment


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
                    # by default remove all nested Foreign keys
                    if k in model_fks and "fks" in include:
                        continue
                    else:
                        all_fields.remove(k)

            # also remove all SerializerMethodFields
            for k, v in self.fields.items():
                if isinstance(v, serializers.SerializerMethodField):
                    all_fields.remove(k)

            if exclude:
                deep_excludes = {}
                shallow_excludes = set()
                for e in exclude:
                    if isinstance(e, tuple):
                        deep_excludes[e[0]] = e[1]
                    else:
                        shallow_excludes.add(e)
                all_fields -= set(shallow_excludes)
                if deep_excludes:
                    self.excludes = deep_excludes
            if include:
                all_fields |= set(include)

        for fn in all_fields:
            if fn in self.fields:
                field = self.fields[fn]
                if isinstance(field, serializers.Serializer) and fn in model_fks:
                    self.select_related.append(fn)

        for fn in list(self.fields.keys()):
            if fn not in all_fields:
                del self.fields[fn]

    def to_representation(self, instance, excludes=None):
        """
        Object instance -> Dict of primitive datatypes.
        """

        if excludes is None and hasattr(self, "excludes"):
            excludes = self.excludes
        if excludes is None:
            excludes = {}
        ret = OrderedDict()
        fields = self._readable_fields
        for field in fields:
            try:
                attribute = field.get_attribute(instance)
            except SkipField:
                continue

            # We skip `to_representation` for `None` values so that fields do
            # not have to explicitly deal with that case.
            #
            # For related fields with `use_pk_only_optimization` we need to
            # resolve the pk value.
            check_for_none = attribute.pk if isinstance(attribute, PKOnlyObject) else attribute
            if check_for_none is None:
                ret[field.field_name] = None
            else:
                fn = field.field_name
                if isinstance(field, ScreenXSerializer):
                    fe = {}
                    if fn in excludes:
                        fe = excludes[fn]
                    if fe is not None:
                        ret[fn] = field.to_representation(attribute, fe)
                else:
                    if fn not in excludes:
                        ret[fn] = field.to_representation(attribute)
        return ret

    @classmethod
    def many_init(cls, *args, **kwargs):
        ret = super().many_init(*args, **kwargs)
        sr = getattr(ret.child, "select_related", None)
        if sr is not None and ret.instance:
            ret.instance = ret.instance.select_related(*sr)
        return ret

    @property
    def instance_ids(self):
        return {
            obj.pk for obj
            in (
                [self.instance] if isinstance(self.instance, self.Meta.model) else self.instance
            )
        }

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
