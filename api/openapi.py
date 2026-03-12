import html
import types
import typing
from typing import Callable
from urllib.parse import quote_plus

import drf_spectacular.plumbing as spect_plumbing
from drf_spectacular.drainage import set_override
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import build_serializer_context
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, _SerializerType
from rest_framework.serializers import BaseSerializer, ListSerializer

from api.serializers import ScreenXSerializer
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
        return {**core, "description": doc} if doc else core

    if origin in (typing.Required, typing.NotRequired, getattr(typing, "ReadOnly", sentinel)):
        return resolve_annotated_type_hint(args[0])

    # if isinstance(hint, types.GenericAlias):  # type X[T] = list[T]
    #     return resolve_annotated_type_hint(hint.evaluate_value())
    #
    # if isinstance(hint, typing.TypeAliasType):  # type X = str
    #     return resolve_annotated_type_hint(hint.__value__)

    return typing.cast(dict, spect_plumbing.resolve_type_hint(hint))


def _resolve_typeddict(hint: type):
    """patches drf_spectacular.plumbing._resolve_typeddict to support Annotated[X, 'docs']"""
    required = None

    if hasattr(hint, '__required_keys__'):
        required = [h for h in hint.__required_keys__]

    return spect_plumbing.build_object_type(
        properties={
            k: resolve_annotated_type_hint(v)
            for k, v in typing.get_type_hints(hint, include_extras=True).items()
        },
        required=required,
        description=spect_plumbing.get_doc(hint),
    )

# TODO: upstream?
spect_plumbing._resolve_typeddict = _resolve_typeddict


class ScreenxAutoSchema(AutoSchema):

    def create_sx_serializer(self, include: list[str], *, unwrap_list: bool):
        assert isinstance(self.view, ReadOnlyModelViewSet)
        serializer: type[ScreenXSerializer] = self.view.serializer_class  # type:ignore
        instance = serializer([], many=True, include=include, context=build_serializer_context(self.view))
        if isinstance(instance, ListSerializer) and unwrap_list:
            instance = instance.child
            assert isinstance(instance, ScreenXSerializer)
        return instance

    def get_response_serializers(self):
        if isinstance(self.view, ReadOnlyModelViewSet):
            instance = self.create_sx_serializer(["all"], unwrap_list= self.view.action != "list")
        else:
            instance = super().get_response_serializers()

        # mark root serializers - they are different since we enable include=all, while nested serializers generally have pre-configured includes
        for s in instance.values() if isinstance(instance, dict) else [instance]:
            if s is not None:
                if isinstance(s, ListSerializer):
                    s = s.child
                set_override(s, "component_name", self._get_serializer_name(s, "response") + "Root")
        return instance


    def _postprocess_serializer_schema(self, schema: dict, serializer, direction):
        if isinstance(serializer, ScreenXSerializer):
            default_includes_serializer = type(serializer)([], many=True, include=[], context=build_serializer_context(self.view))
            if isinstance(default_includes_serializer, ListSerializer):
                default_includes_serializer = default_includes_serializer.child
            required = schema.get('required', [])
            required = [r for r in required if r in default_includes_serializer.fields]
            schema["required"] = required

        return super()._postprocess_serializer_schema(schema, serializer, direction)
