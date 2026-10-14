from typing import TypedDict

import pytest
from drf_spectacular.plumbing import ComponentRegistry
from drf_spectacular.utils import extend_schema_field

from api.openapi import ScreenxAutoSchema, batched_field_schema
from api.serializers import BatchedMethodField
from api.views import ReadOnlyModelViewSet
from screenx.api.serializers import ProjectSerializer
from screenx.models import Project


class MySerializer(ProjectSerializer):
    pass

class SomeApiViewSet(ReadOnlyModelViewSet):
    serializer_class = MySerializer


@pytest.mark.django_db
def test_serializer_hook_registered_and_includable():
    def mkproject(id):
        return Project.objects.create(id=id, name=f"Test project {id}")

    p1, p2, p3 = mkproject(1), mkproject(2), mkproject(3)
    MySerializer.hook(
        "testhook",
        lambda ids: {i: f"test-{i}" for i in ids if i != 2},
        schema=str,
        default=None
    )

    data = MySerializer([p1, p2, p3], many=True).data
    assert all("testhook" not in row for row in data)

    data = MySerializer([p1, p2, p3], many=True, include=["testhook"]).data
    rows = {row["pk"]: row for row in data}
    assert rows[p1.pk]["testhook"] == "test-1"
    assert rows[p2.pk]["testhook"] is None
    assert rows[p3.pk]["testhook"] == "test-3"


@pytest.mark.django_db
def test_batched_field_tags():
    assert isinstance(MySerializer(allowed=["tags"]).fields["tags"], BatchedMethodField), "test assumption"
    p1 = Project.objects.create(id=1, name="Project with tags")
    p2 = Project.objects.create(id=2, name="Project with tags")
    p1.tags.set(["tag1", "tag999"])
    p2.tags.set(["tag2"])

    data = MySerializer([p1, p2], many=True, allowed=["tags", "pk"]).data
    rows = {row["pk"]: row for row in data}
    assert set(rows[p1.pk]["tags"]) == {"tag1", "tag999"}
    assert set(rows[p2.pk]["tags"]) == {"tag2"}


@pytest.mark.django_db
def test_batched_field_schema_annotation():

    class MyDocDict(TypedDict):
        x: int

    def annotated(ids) -> dict[int, list[int]]:
        return {}

    def generic_any(ids) -> dict[int, int]:
        return {}

    @extend_schema_field(ProjectSerializer(include=["tags"]))
    def with_extend(ids):
        return {}

    @extend_schema_field(ProjectSerializer(include=["user_groups"]))
    def with_extend2(ids):
        return {}

    sch = ScreenxAutoSchema()
    sch.view = SomeApiViewSet(action='list', request=None)
    # DRF-spec requires this get_operation call to initialize it's internal attributes (whaaa!!)
    sch.get_operation("", "", "", "GET", ComponentRegistry())
    assert batched_field_schema(sch, BatchedMethodField(impl=annotated)) == {"type": "array", "items": {"type": "integer"}}
    assert batched_field_schema(sch, BatchedMethodField(impl=generic_any)) == {"type": "integer"}
    assert batched_field_schema(sch, BatchedMethodField(impl=annotated, schema=MyDocDict)) == {
            "type": "object",
            "properties": {"x": {"type": "integer"}},
            'description': 'MyDoc',
            'required': ['x'],
            'title': 'MyDoc'
        }
    assert batched_field_schema(sch, BatchedMethodField(impl=with_extend)) == {'$ref': '#/components/schemas/Project'}
    proj = sch.registry["Project", "schemas"]
    assert proj.schema is not None
    assert proj.schema["type"] == "object"
    assert "tags" in proj.schema["properties"]
    assert "user_groups" not in proj.schema["properties"]
    assert "tags" in proj.schema["required"]

    # TODO: existing schema issue: different serializer settings maps to the same type
    # assert batched_field_schema(sch, BatchedMethodField(impl=with_extend)) == {'$ref': '#/components/schemas/Project2'}
