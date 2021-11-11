from collections import OrderedDict
from django.db.models import ForeignKey

from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.fields import SkipField
from rest_framework.relations import PKOnlyObject

from api.mixins import BaseNestedModelSerializer
from django.core.exceptions import FieldDoesNotExist
from screenx.models import Attachment
from rest_framework.fields import (  # NOQA # isort:skip
    SkipField, empty
)

from rest_framework.settings import api_settings
from django.core.exceptions import ValidationError as DjangoValidationError

from collections import OrderedDict
from collections.abc import Mapping
from rest_framework.fields import get_error_detail, set_value

import os


class ScreenXSerializer(BaseNestedModelSerializer):

    class Meta:
        exclude = []
        foreing_keys = []
        many_foreing_keys = []
        only_for_delete = []
        nested_fields = []

    pk = serializers.IntegerField(read_only=True)
    _label = serializers.CharField(source='__str__', read_only=True)

    def __init__(self, instance=None, allowed=None, include=None, exclude=None, foreign=False, **kwargs):
        super().__init__(instance, **kwargs)
        self.foreign = foreign
        self.nested = not foreign
        all_fields = set(self.fields.keys())
        model_fks = set()
        for field in self.Meta.model._meta.get_fields():
            if isinstance(field, ForeignKey):
                model_fks.add(field.name)

        self.select_related = []
        if (allowed and "all" in allowed) or (include and "all" in include):
            pass
        elif allowed:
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

    def to_internal_value(self, data):
        """
        Dict of native values <- Dict of primitive datatypes.
        """
        if self.foreign:
            if not "pk" in data:
                if not "id" in data:
                    raise ValidationError("Missing pk or id field")
                else:
                    return data["id"]
            else:
                return data["pk"]

        if not isinstance(data, Mapping):
            message = self.error_messages['invalid'].format(
                datatype=type(data).__name__
            )
            raise ValidationError({
                api_settings.NON_FIELD_ERRORS_KEY: [message]
            }, code='invalid')

        ret = OrderedDict()
        errors = OrderedDict()
        fields = self._writable_fields

        if isinstance(self, ScreenXSerializer):
            fields = (l for l in (*[x for x in fields], self.fields["id"]))

        for field in fields:
            if isinstance(field, ScreenXSerializer) and field.foreign:
                primitive_value = field.to_internal_value(field.get_value(data))
                set_value(ret, [f"{field.field_name}_id"], primitive_value)
                continue
            validate_method = getattr(self, 'validate_' + field.field_name, None)
            primitive_value = field.get_value(data)
            try:
                validated_value = field.run_validation(primitive_value)
                if validate_method is not None:
                    validated_value = validate_method(validated_value)
            except ValidationError as exc:
                errors[field.field_name] = exc.detail
            except DjangoValidationError as exc:
                errors[field.field_name] = get_error_detail(exc)
            except SkipField:
                pass
            else:
                set_value(ret, field.source_attrs, validated_value)

        if errors:
            raise ValidationError(errors)
        return ret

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

    def create(self, validated_data):
        related_data = self._extract_nested_data(validated_data)
        instance = super().create(validated_data)
        for key, data in related_data.items():
            if data["many"]:
                if data["nested"]:
                    if data["direct"]:
                        self.update_nested_many_direct(instance, key, data["validated_data"], data["field"],
                                                       data["serializer"])
                    else:
                        self.update_nested_many_indirect(instance, key, data["validated_data"], data["field"],
                                                         data["serializer"])
                else:
                    remote_objects = []
                    remote_model = data["field"].remote_field.model
                    for idx in data["validated_data"]:
                        remote_objects.append(remote_model.objects.get(pk=idx))
                    m2m_manager = getattr(instance, data["field"].name)
                    m2m_manager.set(remote_objects)
            elif data["nested"]:
                pass

        return instance

    def _extract_nested_data(self, validated_data):
        related_data = OrderedDict()
        for field_name, field in self.fields.items():
            if field.read_only:
                continue
            try:
                related_field, direct = self._get_related_field(field)
            except FieldDoesNotExist:
                continue

            if isinstance(field, serializers.ListSerializer) and \
                    isinstance(field.child, ScreenXSerializer):
                if field.source not in validated_data:
                    # Skip field if field is not required
                    continue

                vd = validated_data.pop(field.source)
                related_data[field_name] = {
                    "field": related_field,
                    "serializer": field.child,
                    "source": field.source,
                    "validated_data": vd,
                    "many": True,
                    "nested": field.child.nested,
                    "direct": direct
                }

            elif isinstance(field, ScreenXSerializer):
                if field.source not in validated_data:
                    continue

                if validated_data.get(field.source) is None:
                    if direct:
                        # Don't process null value for direct relations
                        # Native create/update processes these values
                        continue
                if field.foreign:
                    continue

                vd = validated_data.pop(field.source)
                # Reversed one-to-one looks like direct foreign keys but they
                # are reverse relations
                related_data[field_name] = {
                    "field": related_field,
                    "serializer": field,
                    "source": field.source,
                    "validated_data": vd,
                    "many": False,
                    "nested": field.nested,
                    "direct": direct
                }
        return related_data

    def update(self, instance, validated_data):
        related_data = self._extract_nested_data(validated_data)
        super().update(instance, validated_data)
        for key, data in related_data.items():
            if data["many"]:
                if data["nested"]:
                    if data["direct"]:
                        self.update_nested_many_direct(instance, key, data["validated_data"], data["field"], data["serializer"])
                    else:
                        self.update_nested_many_indirect(instance, key, data["validated_data"], data["field"], data["serializer"])
                else:
                    remote_objects = []
                    remote_model = data["field"].remote_field.model
                    for idx in data["validated_data"]:
                        remote_objects.append(remote_model.objects.get(pk=idx))
                    m2m_manager = getattr(instance, data["field"].name)
                    m2m_manager.set(remote_objects)
            elif data["nested"]:
                pass

        return instance

    def update_nested_many_direct(self, instance, key, in_data, field, serializer):
        remote_objects = []
        remote_model = field.remote_field.model
        for idx, d in enumerate(in_data):
            if "pk" in d or "id" in d:
                nestedObj = remote_model.objects.get(pk=d["pk"] or d["id"])
                nestedObj.__dict__.update(**d)
            else:
                nestedObj = remote_model(**d)
            nestedObj.save()
            remote_objects.append(nestedObj)
        m2m_manager = getattr(instance, field.name)
        m2m_manager.set(remote_objects)
        return instance

    def update_nested_many_indirect(self, instance, key, in_data, field, serializer):
        remote_objects = set()
        remote_model = field.model
        for d, i in zip(in_data, self.initial_data[key]):
            if "pk" in i or "id" in i:
                nestedObj = remote_model.objects.get(pk=i.get("pk") or i.get("id"))
                nestedObj.__dict__.update(**{**d, field.name: instance})
            else:
                nestedObj = remote_model(**{**d, field.name: instance})
            nestedObj.save()
            remote_objects.add(nestedObj)

        m2m_manager = getattr(instance, serializer.source or key)
        for r in m2m_manager.all():
            if r not in remote_objects:
                r.delete()
        return instance


class AttachmentSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        # default_fields = [
        #     *ScreenXSerializer.Meta.default_fields, "type", "object_id",
        #     "objecttype", "filename", "file"
        # ]
        # fields = [
        #     *ScreenXSerializer.Meta.fields, "type", "object_id", "objecttype", "filename", "file"
        # ]
        # read_only_fields = [*ScreenXSerializer.Meta.read_only_fields, "filename"]
        model = Attachment

    filename = serializers.SerializerMethodField()

    def get_filename(self, obj):
        return os.path.split(obj.file.name)[1]



class AttachmentMixin(serializers.Serializer):
    attachments = serializers.SerializerMethodField()

    def get_attachments(self, obj):
        return AttachmentSerializer(Attachment.get_attachments(obj), many=True).data

    def update(self, instance, validated_data):
        super().update(instance, validated_data)

        attachments = set(a["id"] for a in self.initial_data["attachments"] if "id" in a)
        for r in Attachment.get_attachments(instance):
            if r.pk not in attachments:
                r.delete()

        return instance
