from typing import AbstractSet, Callable, Any, Iterable, TypedDict, override
from collections import OrderedDict
from datetime import datetime

from ModelTracker.models import History
import django.db.models
from django.db.models import ForeignKey, ManyToManyField, QuerySet

from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.fields import SkipField, empty
from rest_framework.relations import PKOnlyObject

# from screenx.models import Attachment

from rest_framework.settings import api_settings
from django.core.exceptions import ValidationError as DjangoValidationError

from collections.abc import Mapping
from rest_framework.fields import get_error_detail

from django.contrib.contenttypes.models import ContentType
from collections import defaultdict
from taggit import models as tg_models


class BatchedMethodField(serializers.Field):
    """Like SerializerMethodField, but method returns dict[int, T] and is executed only once in multi=True serializers.

    Must be provided exactly one of:
      * ``impl``  - a callable ``(instance_ids) -> dict[pk, value]``
      * ``method`` - name of serializer method, with an equivalent signature

    If an object is missing from the result, an exception is raised, unless ``default`` value is provided
    """

    def __init__(self, *,
                 method: str | None = None,
                 impl: Callable[[Iterable[int]], dict[int, Any]] | None = None,
                 schema: Any = None,
                 default: Callable[[], Any] | Any = empty,
                 **kwargs):
        if (method is None) == (impl is None):
            raise ValueError("specify exactly one of `method` or `impl`")
        self.method = method
        self.impl = impl
        self.cache: dict[int, Any] | None = None
        self.schema = schema
        kwargs.setdefault("read_only", True)
        kwargs.setdefault("source", '*')
        super().__init__(default=default, **kwargs)

    @override
    def bind(self, field_name: str, parent: serializers.BaseSerializer):
        if self.impl is None:
            assert self.method is not None
            self.impl = getattr(parent, self.method)

        super().bind(field_name, parent)

    def prepare(self, parent: "ScreenXSerializer", instance_ids: Iterable[int]):
        assert self.cache is None, f"no BatchedMethodField reuse allowed! prev ids: {set(self.cache.keys())}, new ids: {set(instance_ids)}"

        assert self.impl is not None
        if not instance_ids:
            self.cache = {}
        else:
            batch = self.impl(instance_ids)
            assert isinstance(batch, Mapping)
            assert set(instance_ids).issuperset(batch.keys()), f"BatchedMethodField {self.field_name} returned spurious IDs: {batch.keys() - set(instance_ids)}, expected: {set(instance_ids)}"
            self.cache = batch

    @override
    def to_representation(self, value):
        cache = self.cache
        assert cache is not None
        if isinstance(value, int):
            id = value
        elif isinstance(value, dict):
            id = value["id"]
        else:
            id = value.pk

        if id in cache:
            return cache[id]

        if self.default is empty:
            raise ValueError(f"batch result of {self.field_name} is missing ID {id!r}")
        if callable(self.default):
            return self.default()
        return self.default


class TagsMixin(serializers.Serializer):
    tags = BatchedMethodField(
        method="batched_tags",
        help_text="String tags attached to the object",
        default=()
    )

    def batched_tags(self, instance_ids: Iterable[int]) -> dict[int, list[str]]:
        obj2tags = defaultdict(list)
        ct = ContentType.objects.get_for_model(self.Meta.model)
        for oid, tag in tg_models.TaggedItem.objects.filter(
            object_id__in=instance_ids, content_type=ct
        ).values_list("object_id", "tag__name"):
            obj2tags[oid].append(tag)
        return {oid: obj2tags[oid] for oid in obj2tags}


class ModelTrackerMixin(serializers.Serializer):
    last_record = BatchedMethodField(method="batched_last_record", default=None)
    all_records = BatchedMethodField(method="batched_all_records", default=())

    class RecordDict(TypedDict):
        done_by: str
        done_on: datetime

    def _prepare_tracks(self, instance_ids) -> dict[int, list[RecordDict]]:
        obj2tracks = defaultdict(list[self.RecordDict])
        table_name = self.Meta.model.objects.model._meta.db_table
        for pk, done_by, done_on in History.objects.filter(
            primary_key__in=instance_ids, table=table_name
        ).order_by("-done_on").values_list(
            "primary_key", 'done_by', 'done_on'
        ):
            obj2tracks[int(pk)].append({
                "done_by": done_by,
                "done_on": done_on
            })
        return obj2tracks

    def batched_all_records(self, instance_ids) -> dict[int, list]:
        return self._prepare_tracks(instance_ids)

    def batched_last_record(self, instance_ids) -> dict[int, RecordDict | None]:
        return {
            pk: (tracks[0] if tracks else None)
            for pk, tracks in self._prepare_tracks(instance_ids).items()
        }


class ScreenXSerializer(
    serializers.ModelSerializer, TagsMixin
):

    class Meta:
        exclude = []
        include = []

    @classmethod
    def hook[T](cls, name: str,
                     fc: Callable[[Iterable[int]], dict[int, T]],
                     schema: type[T] | None = None,
                     **kwargs):
        """
        Add additional optional field to this model.

        fc: called with the list of IDs, returns dict of id -> value
        fc should have type annotations for OpenAPI
        kwargs is passed to BatchedMethodField, notable args:
        * schema: OpenAPI schema object
        * default: default values for object not returned from fc
        * allow_null
        * help_text
        """
        # TODO: enforce
        # return_type = inspect.signature(fc).return_annotation
        # assert schema or typing.get_origin(return_type) in (Mapping, dict, defaultdict), \
        #         f"{cls.__name__}.hook({name!r}, ...) requires schema argument or `fc` must return dict/Mapping ({return_type})"

        cls._declared_fields[name] = BatchedMethodField(impl=fc, schema=schema, **kwargs)

    pk = serializers.IntegerField(read_only=True, help_text="Primary key (object ID)")
    _label = serializers.CharField(
        source='__str__', read_only=True,
        help_text=(
            "Textual representation of the object. "
            "Useful for user-visible text, but do not rely on the specific format."
        )
    )
    _natural_key = serializers.SerializerMethodField(
        help_text="If not null, another unique identifier"
    )

    def get__natural_key(self, obj) -> str | None:
        nk = getattr(obj, "natural_key", None)
        if nk is None:
            return None
        ret = nk()
        if isinstance(ret, tuple) and len(ret) == 1:
            ret = ret[0]
        return ret

    def __init__(
        self,
        instance: Iterable[django.db.models.Model] | django.db.models.Model | None = None,
        allowed: Iterable[str] | None = None,
        include: Iterable[str] | None = None,
        exclude: Iterable[str] | None = None,
        foreign: bool = False,
        include_params: Mapping[str, Any] | None = None,
        **kwargs
    ):
        super().__init__(instance, **kwargs)
        Model: type[django.db.models.Model] = self.Meta.model
        self.foreign = foreign
        self.nested = not foreign
        all_fields = set[str](self.fields.keys())
        model_fks = set[str]()
        model_m2m = set[str]()
        for field in Model._meta.get_fields():
            if isinstance(field, ForeignKey):
                model_fks.add(field.name)
            elif isinstance(field, ManyToManyField):
                model_m2m.add(field.name)

        self.select_related = []
        self.prefetch_related = []
        self.include_params = include_params or {}
        if (allowed and "all" in allowed) or (include and "all" in include):
            pass
        elif allowed:
            all_fields = set(allowed)
        else:
            all_fields -= model_m2m
            include = set(include) if include else set()
            include.update(getattr(self.Meta, "include", None) or [])
            for k, v in self.fields.items():
                if isinstance(v, serializers.BaseSerializer):
                    # by default remove all nested Foreign keys
                    if k in model_fks and "fks" in include:
                        continue
                    all_fields.discard(k)

            # also remove all SerializerMethodFields and BatchedMethodField
            # (they are only included when explicitly requested)
            for k, v in self.fields.items():
                if (
                    k in all_fields
                    and isinstance(v, (serializers.SerializerMethodField, BatchedMethodField))
                    and k != '_natural_key'
                ):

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
        if not hasattr(Model, "natural_key"):
            all_fields.discard("_natural_key")

        for fn in all_fields:
            if fn in self.fields:
                field = self.fields[fn]
                if isinstance(field, serializers.Serializer):
                    if fn in model_fks:
                        self.select_related.append(fn)
                    elif fn in model_m2m:
                        self.prefetch_related.append(fn)

        for fn in list(self.fields.keys()):
            if fn not in all_fields:
                del self.fields[fn]

        for fld in self.fields.values():
            if isinstance(fld, BatchedMethodField):
                fld.prepare(self, self.instance_ids)

    def run_validation(self, data=serializers.empty):
        """
        We override the default `run_validation`, because the validation
        performed by validators and the `.validate()` method should
        be coerced into an error dictionary with a 'non_fields_error' key.
        """
        (is_empty_value, data) = self.validate_empty_values(data)
        if is_empty_value:
            return data

        value = self.to_internal_value(data)
        try:
            self.run_validators(value)
            value = self.validate(value)
            if not self.foreign:
                value.update({key: val for key, val in data.items() if key in {"pk", "id"}})
                # pass
            assert value is not None, '.validate() should return the validated data'
        except (ValidationError, DjangoValidationError) as exc:
            raise ValidationError(detail=serializers.as_serializer_error(exc)) from exc

        return value

    def to_internal_value(self, data):
        """
        Dict of native values <- Dict of primitive datatypes.
        """
        if data is None and self.allow_null:
            return None

        if not isinstance(data, Mapping):
            message = self.error_messages['invalid'].format(
                datatype=type(data).__name__
            )
            raise ValidationError({
                api_settings.NON_FIELD_ERRORS_KEY: [message]
            }, code='invalid')

        if self.foreign:
            if "pk" not in data:
                if "id" not in data:
                    raise ValidationError("Missing pk or id field")
                return data["id"]
            else:
                return data["pk"]

        ret = OrderedDict()
        errors = OrderedDict()
        fields = self._writable_fields
        fields = (x for x in (*[x for x in fields], self.fields["id"]))

        for field in fields:
            if isinstance(field, ScreenXSerializer) and field.foreign:
                primitive_value = field.to_internal_value(field.get_value(data))
                self.set_value(ret, [f"{field.field_name}_id"], primitive_value)
                continue
            assert field.field_name is not None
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
                self.set_value(ret, field.source_attrs, validated_value)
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
        if isinstance(ret, QuerySet):
            sr = getattr(ret.child, "select_related", None)
            pr = getattr(ret.child, "prefetch_related", None)
            if sr is not None and ret.instance and sr:
                ret.instance = ret.instance.select_related(*sr)
            if pr is not None and ret.instance and pr:
                ret.instance = ret.instance.prefetch_related(*pr)
        return ret

    @property
    def instance_ids(self) -> AbstractSet[int]:
        if self.instance is None:
            return set()
        return {
            obj.pk for obj
            in (
                [self.instance] if isinstance(self.instance, self.Meta.model) else self.instance
            )
        }

    def extract_rel_data(self, validated_data):
        related_data = {}
        for field_name, field in self.fields.items():
            if field.read_only:
                continue
            if (
                isinstance(field, serializers.ListSerializer)
                and isinstance(field.child, ScreenXSerializer)
            ):
                if field.source not in validated_data:
                    continue
                related_data[field.source] = validated_data.pop(field.source)
            elif isinstance(field, ScreenXSerializer):
                if field.foreign:
                    continue

                related_data[field.source] = validated_data.pop(field.source)
        return related_data

    def process_m2m(self, data, model, current_set, model_attrs, data_attrs):
        # current_ids = {obj.pk: obj for obj in current_set.all()}
        checked = []
        to_create = []
        for d in data:
            rt = tuple(d.get(attr) for attr in data_attrs)
            d_id = d.get("pk", d.get("id"))
            if d_id:
                r = model.objects.get(pk=d_id)
                checked.append(r)
            else:
                r = model(**{k: v for k, v in zip(model_attrs, rt)})
                to_create.append(r)
        model.objects.bulk_create(to_create)
        current_set.set([*checked, *to_create])

    def process_intermediate_model(
        self, instance, data, model, current_set, model_attrs, data_attrs, related_instance_field
    ):
        current_objects = {
            tuple(getattr(obj, attr) for attr in model_attrs): obj
            for obj in current_set.all()
        }
        checked = {}
        to_create = []
        for d in data:
            rt = tuple(d.get(attr) for attr in data_attrs)
            if rt in checked:
                pass
            elif rt in current_objects:
                checked[rt] = current_objects.pop(rt)
            else:
                r = model(
                    **{related_instance_field: instance.pk},
                    **{k: v for k, v in zip(model_attrs, rt)}
                )
                to_create.append(r)
                checked[rt] = r
        model.objects.bulk_create(to_create)
        for obj in current_objects.values():
            obj.delete()

    def save_related(self, instance, related_data):
        if related_data:
            raise Exception("All related data has to be processed in inherited models")

    def create(self, validated_data):
        related_data = self.extract_rel_data(validated_data)
        instance = super().create(validated_data)
        self.save_related(instance, related_data)
        return instance

    def update(self, instance, validated_data):
        related_data = self.extract_rel_data(validated_data)
        super().update(instance, validated_data)
        self.save_related(instance, related_data)
        return instance
