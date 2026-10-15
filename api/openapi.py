import html
import inspect
import typing
from collections import defaultdict
from typing import Any, Callable, Mapping, override
from urllib.parse import quote_plus

import drf_spectacular.plumbing as spect_plumbing
from django.db import models
from drf_spectacular.drainage import get_override, set_override, warn
from drf_spectacular.extensions import OpenApiSerializerFieldExtension
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import build_serializer_context, force_instance
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, _SerializerType
from rest_framework.serializers import BaseSerializer, ListSerializer

from api.serializers import BatchedMethodField, ScreenXSerializer
from api.views import ReadOnlyModelViewSet

# A bunch of hacks to make DRF Spectacular work with ScreenXSerializer API:
#  * Support documentation TypedDict through typing.Annotated[T, "blabla"]
#  * Generate documentation for excluded-by-default fields (as if user used include=all)
#      - however, excluded-by-default fields are always optional
#  * Support serializers which cannot be instantiated without a list or instance


sentinel = object()


def resolve_annotated_type_hint(hint) -> dict:
    """
    Resolves type hint with Annotated[T, "something"] added to description
    """
    origin = typing.get_origin(hint)
    args = typing.get_args(hint)
    if origin is typing.Annotated:
        core = resolve_annotated_type_hint(args[0])
        doc = next((s for s in args if isinstance(s, str)), None)
        field = next((
            field for s in args
            if (field := getattr(s, "field", s))
            if isinstance(field, models.Field)
        ), None
        )
        if not field:
            return {**core, "description": doc} if doc else core

        auto_schema = ScreenxAutoSchema()
        field_mapped = auto_schema._map_model_field(field, 'response')
        auto_schema._insert_field_validators(field, field_mapped)
        assert isinstance(field_mapped, dict)
        if field_mapped.get("type") != core["type"]:
            # different type, let's just use "nullable", "description", fields

            result = core
            for k in field_mapped.keys() & {"nullable", "description"}:
                result[k] = field_mapped[k]
        else:
            result = field_mapped
        # full_name = f"**{field.verbose_name}**" if field.verbose_name else ""
        # ht = full_name + ": " + field.help_text if field.help_text and full_name
        # else field.help_text or full_name
        # doc = ht + "\n" + doc if doc and ht else doc or ht
        if field.verbose_name:
            result.setdefault("title", field.verbose_name)
        if doc:
            result["description"] = (
                doc if "description" not in result
                else f"{doc}\n{result['description']}"
            )
        return result

    if origin in (typing.Required, typing.NotRequired, getattr(typing, "ReadOnly", sentinel)):
        return resolve_annotated_type_hint(args[0])

    # if isinstance(hint, types.GenericAlias):  # type X[T] = list[T]
    #     return resolve_annotated_type_hint(hint.evaluate_value())
    #
    # if isinstance(hint, typing.TypeAliasType):  # type X = str
    #     return resolve_annotated_type_hint(hint.__value__)

    return typing.cast(dict, spect_plumbing.resolve_type_hint(hint))


def _resolve_typeddict(hint: type):
    """Patches drf_spectacular.plumbing._resolve_typeddict to support Annotated[X, 'docs']."""
    required = None

    if hasattr(hint, '__required_keys__'):
        required = [h for h in hint.__required_keys__]

    name = hint.__name__.removesuffix("Dict")

    return spect_plumbing.build_object_type(
        properties={
            k: resolve_annotated_type_hint(v)
            for k, v in typing.get_type_hints(hint, include_extras=True).items()
        },
        required=required,
        description=spect_plumbing.get_doc(hint) or name,
        title=name
    )


# TODO: upstream?
spect_plumbing._resolve_typeddict = _resolve_typeddict

def batched_field_schema(auto_schema: 'ScreenxAutoSchema', field: BatchedMethodField) -> dict:
    """OpenAPI schema for the per-object value returned by a batched-field."""

    if field.schema is not None:
        if isinstance(field.schema, dict):
            return dict(field.schema)
        return resolve_annotated_type_hint(field.schema)
    assert field.impl is not None

    if (override := get_override(field, 'field') or get_override(field.impl, 'field')):
        result = auto_schema._map_serializer_field(force_instance(override), 'response')
        assert result is not None, f"{field.field_name} annotated with @extend_schema_field({override}) does not have mappable schema"
        return result

    hint = inspect.signature(field.impl).return_annotation
    origin = typing.get_origin(hint)
    if origin is None or origin is Any:
        warn(f"Could not derive schema for BatchedMethodField {type(field.parent).__name__}.{field.field_name}. "
             "Add a return type hint dict[int, T], add schema= override or apply @extend_schema_field on the method")
        return {"type": "object", "description": "TODO"}
    assert origin in (dict, Mapping, defaultdict), f"{field} return type is not Mapping: {hint}"
    args = typing.get_args(hint)
    assert len(args) == 2
    assert args[0] is int, f"{field} return type is not keyed by ID: {hint}"
    value_type = args[1]
    assert value_type not in (None, typing.Any), f"{field} return type is non-specific: {hint}"
    return resolve_annotated_type_hint(value_type)

class BatchedMethodFieldSpectacularExtension(OpenApiSerializerFieldExtension):
    target_class = BatchedMethodField

    @override
    def map_serializer_field(self, auto_schema, direction):  # type: ignore TODO: incorrect baseclass type annotation (it accepts None in reality, see openapi.py:664)
        return batched_field_schema(auto_schema, self.target)

class ScreenxAutoSchema(AutoSchema):

    def create_sx_serializer(self, include: list[str], *, unwrap_list: bool):
        assert isinstance(self.view, ReadOnlyModelViewSet)
        serializer: type[ScreenXSerializer] = self.view.serializer_class  # type:ignore
        instance = serializer(
            [], many=True, include=include, context=build_serializer_context(self.view)
        )
        if isinstance(instance, ListSerializer) and unwrap_list:
            instance = instance.child
            assert isinstance(instance, ScreenXSerializer)
        return instance

    def get_response_serializers(self):
        if isinstance(self.view, ReadOnlyModelViewSet):
            instance = self.create_sx_serializer(["all"], unwrap_list=self.view.action != "list")
        else:
            instance = super().get_response_serializers()

        # mark root serializers - they are different since we enable include=all,
        # while nested serializers generally have pre-configured includes
        for s in instance.values() if isinstance(instance, dict) else [instance]:
            if s is not None:
                unwrapped = s.child if isinstance(s, ListSerializer) else s
                set_override(unwrapped,
                             "component_name",
                             self._get_serializer_name(unwrapped, "response") + "Root")
        return instance

    def _postprocess_serializer_schema(self, schema: dict, serializer, direction):
        from django_utils.middleware import get_current_request
        req = get_current_request()
        allow_html = req and 'html' in req.GET
        # Root ScreenXSerializer are initialized with include=['all']
        if isinstance(serializer, ScreenXSerializer)\
                and 'all' in serializer._kwargs.get('include', []):
            default_includes_serializer = type(serializer)(
                [], many=True, include=[], context=build_serializer_context(self.view)
            )
            if isinstance(default_includes_serializer, ListSerializer):
                default_includes_serializer = default_includes_serializer.child
            assert isinstance(default_includes_serializer, ScreenXSerializer)
            required = schema.get('required', [])
            # old_required = {*required}
            required = [r for r in required if r in default_includes_serializer.fields]
            schema["required"] = required

            for name, prop in schema["properties"].items():
                if name not in default_includes_serializer.fields:
                    # req = "" if name in old_required else "optional "
                    if allow_html:
                        note = (
                            "<span style='font-size: 0.667rem'>(Only with <code>"
                            f"?include={html.escape(quote_plus(name))}</code>)</span>"
                        )
                    else:
                        note = f"(Only with ?include={html.escape(quote_plus(name))})"
                    if "description" in prop:
                        prop["description"] += ("<br>" if allow_html else " ") + note
                    else:
                        prop["description"] = note
            # schema["x-screenx-include-default"] = [*default_includes_serializer.fields.keys()]

        return super()._postprocess_serializer_schema(schema, serializer, direction)

    def get_extensions(self):
        if isinstance(self.view, ReadOnlyModelViewSet):
            instance = self.create_sx_serializer([], unwrap_list=True)
            return {"x-screenx-include-default": [*instance.fields.keys()]}

        return {}

    # def get_operation(self, path, path_regex, path_prefix, method, registry):
    #     op = super().get_operation(path, path_regex, path_prefix, method, registry)
    #
    #     if op and isinstance(self.view, ReadOnlyModelViewSet):
    #         # add include/exclude/allowed parameters
    #         full = self.create_sx_serializer([], unwrap_list=True)
    #         full_fields = {*full.fields.keys()}
    #         default = self.create_sx_serializer([], unwrap_list=True)
    #         default_fields = {*default.fields.keys()}
    #
    #         serializer_params = [
    #             OpenApiParameter(
    #                 "include", OpenApiTypes.STR,
    #                 location='query',
    #                 enum=[*sorted(full_fields - default_fields)],
    #                 description="Include these optional serializer properties in the response. "
    #                             "Note that properties are usually not included by default for performance reason, so consider lowering page size accordingly to avoid timeouts."
    #             ),
    #             OpenApiParameter(
    #                 "exclude", OpenApiTypes.STR,
    #                 location='query',
    #                 enum=[*sorted(default_fields)],
    #                 description="Exclude these fields from the response objects."
    #                             "Note that OpenAPI *required* does not necessarily apply when this parameter is used"
    #             ),
    #             OpenApiParameter(
    #                 "allowed", OpenApiTypes.STR,
    #                 location='query',
    #                 enum=[*sorted(full_fields)],
    #                 description="Only include these fields in the response object. "
    #                             "Note that OpenAPI *required* does not apply when this parameter is used"
    #             ),
    #         ]
    #
    #         op["parameters"] = [*op.get("parameters", []), *serializer_params]
    #     return op
    def get_override_parameters(self) -> list[OpenApiParameter | _SerializerType]:
        if isinstance(self.view, ReadOnlyModelViewSet):
            # add include/exclude/allowed parameters
            full = self.create_sx_serializer(['all'], unwrap_list=True)
            full_fields = {*full.fields.keys()}
            default = self.create_sx_serializer([], unwrap_list=True)
            default_fields = {*default.fields.keys()}
            include_options = full_fields - default_fields

            return [
                *([OpenApiParameter(
                    "include", OpenApiTypes.STR,
                    location='query',
                    enum=[*sorted(include_options)],
                    description=(
                        "Include these optional serializer properties in the response."
                        f"""{
                             (
                                ' Note that these properties are usually not included by default '
                                'for performance reasons, so consider lowering page '
                                'size accordingly to avoid timeouts.'
                             ) if self.view.action == "list" else ""
                        }"""
                    ),
                    many=len(include_options) > 1
                )] if include_options else []),
                OpenApiParameter(
                    "exclude", OpenApiTypes.STR,
                    location='query',
                    enum=[*sorted(default_fields)],
                    description=(
                        "Exclude these fields from the response objects. "
                        "Note that the OpenAPI *required* flag does not apply "
                        "to excluded properties"
                    ),
                    many=True
                ),
                OpenApiParameter(
                    "allowed", OpenApiTypes.STR,
                    location='query',
                    enum=[*sorted(full_fields)],
                    description=(
                        "Only include these fields in the response object. "
                        "Note that the OpenAPI *required* flag does not apply "
                        "when this parameter is used"
                    ),
                    many=True
                ),
            ]

        return super().get_override_parameters()


def lazy_serializer_hack(f: Callable[[], BaseSerializer]) -> type[BaseSerializer]:
    """
    Example:
        @extend_schema_field(lazy_serializer_hack(lambda: MySerializer([], many=True)))
    """
    # inherits BaseSerializer to make DRF spectacular blush
    # the returns something else when actually called
    class FakeSerializer(BaseSerializer):
        def __new__(cls):
            return f()
    return FakeSerializer
