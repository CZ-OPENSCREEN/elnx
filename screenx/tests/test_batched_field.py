from typing import Any, TypedDict
import pytest

from api.serializers import BatchedMethodField
from api.openapi import batched_field_schema
from screenx.api.serializers import ProjectSerializer
from screenx.models import Project


@pytest.mark.django_db
def test_serializer_hook_registered_and_includable():
    def mkproject(id):
        return Project.objects.create(id=id, name=f"Test project {id}")

    p1, p2, p3 = mkproject(1), mkproject(2), mkproject(3)
    ProjectSerializer.hook(
        "testhook",
        lambda ids: {i: f"test-{i}" for i in ids if i != 2},
        schema=str,
        default=None
    )

    data = ProjectSerializer([p1, p2, p3], many=True).data
    assert all("testhook" not in row for row in data)

    data = ProjectSerializer([p1, p2, p3], many=True, include=["testhook"]).data
    rows = {row["pk"]: row for row in data}
    assert rows[p1.pk]["testhook"] == "test-1"
    assert rows[p2.pk]["testhook"] is None
    assert rows[p3.pk]["testhook"] == "test-3"


@pytest.mark.django_db
def test_batched_field_tags():
    assert isinstance(ProjectSerializer(allowed=["tags"]).fields["tags"], BatchedMethodField), "test assumption"
    p1 = Project.objects.create(id=1, name="Project with tags")
    p2 = Project.objects.create(id=2, name="Project with tags")
    p1.tags.set(["tag1", "tag999"])
    p2.tags.set(["tag2"])

    data = ProjectSerializer([p1, p2], many=True, allowed=["tags", "pk"]).data
    rows = {row["pk"]: row for row in data}
    assert set(rows[p1.pk]["tags"]) == {"tag1", "tag999"}
    assert set(rows[p2.pk]["tags"]) == {"tag2"}


def test_batched_field_schema_annotation():

    class MyDocDict(TypedDict):
        x: int

    def annotated(ids) -> dict[int, list[int]]:
        return {}

    def generic_any(ids) -> dict[int, int]:
        return {}

    assert batched_field_schema(BatchedMethodField(impl=annotated)) == {"type": "array", "items": {"type": "integer"}}
    assert batched_field_schema(BatchedMethodField(impl=generic_any)) == {"type": "integer"}
    assert batched_field_schema(BatchedMethodField(impl=annotated, schema=MyDocDict)) == {
            "type": "object",
            "properties": {"x": {"type": "integer"}},
            'description': 'MyDoc',
            'required': ['x'],
            'title': 'MyDoc'
        }
