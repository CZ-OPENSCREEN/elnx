import json
import pytest
from django.test import Client
from screenx.models import User

@pytest.mark.django_db
def test_returned_schema_yaml(client: Client, admin_user: User):
    client.force_login(admin_user)
    response = client.get("/api/schema/", headers={"Accept": "application/yaml"})
    assert response.status_code == 200
    import yaml
    data = yaml.safe_load(response.content)
    assert "components" in data
    assert "paths" in data
    assert data["openapi"].startswith("3.")

@pytest.mark.django_db
def test_returned_schema(client: Client, subtests, admin_user):
    client.force_login(admin_user)
    response = client.get("/api/schema/", headers={"Accept": "application/json"})
    assert response.status_code == 200
    data = json.loads(response.content)
    assert "components" in data
    assert "paths" in data
    assert data["openapi"].startswith("3.")

    with subtests.test("project-include-allowed-exclude-enum"):
        params = data["paths"]["/api/projects/"]["get"]["parameters"]

        allowed, = (p["schema"] for p in params if p["name"] == "allowed" and p["in"] == "query")
        assert allowed["type"] == "array"
        assert allowed["items"]["type"] == "string"
        assert "pk" in allowed["items"]["enum"]
        assert "name" in allowed["items"]["enum"]
        assert "project_parent" in allowed["items"]["enum"]
        assert "attachments" in allowed["items"]["enum"]
        assert "notebook" in allowed["items"]["enum"], f"missing notebook hook in ?allowed={allowed}"

        include, = (p["schema"] for p in params if p["name"] == "include" and p["in"] == "query")
        assert include["type"] == "array"
        assert include["items"]["type"] == "string"
        assert "pk" not in include["items"]["enum"]
        assert "name" not in include["items"]["enum"]
        assert "project_parent" in include["items"]["enum"]
        assert "attachments" in include["items"]["enum"]
        assert "notebook" in include["items"]["enum"], "missing notebook hook in ?include="

        exclude, = (p["schema"] for p in params if p["name"] == "exclude" and p["in"] == "query")
        assert exclude["type"] == "array"
        assert exclude["items"]["type"] == "string"
        assert "pk" in exclude["items"]["enum"]
        assert "name" in exclude["items"]["enum"]
        assert "project_parent" not in exclude["items"]["enum"]
        assert "attachments" not in exclude["items"]["enum"]
        assert "notebook" not in exclude["items"]["enum"]
        del params, allowed, include, exclude

    with subtests.test("project-ProjectRoot-type"):
        proj_root = data["components"]["schemas"]["ProjectRoot"]

        assert "id" in proj_root["required"]
        assert "name" in proj_root["required"]
        assert "_label" in proj_root["required"]
        assert "attachments" not in proj_root["required"]

        assert proj_root["properties"]["attachments"]["type"] == "array"
        assert "Only with ?include=attachments" in proj_root["properties"]["attachments"]["description"]
        assert proj_root["properties"]["tags"]["type"] == "array"
        assert proj_root["properties"]["tags"]["items"]["type"] == "string"

        ntb_info = proj_root["properties"]["notebook"]  # hook
        assert "notebook" not in proj_root["required"]
        assert ntb_info["type"] == "object"
        assert "Only with ?include=notebook" in ntb_info["description"]
        assert ntb_info["properties"]["records"]["type"] == "integer"
        assert ntb_info["properties"]["url"]["type"] == "string"

        del proj_root, ntb_info

