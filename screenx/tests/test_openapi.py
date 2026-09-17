import json
import pytest

@pytest.mark.django_db
def test_returned_schema_yaml(client):
    response = client.get("/api/schema/", headers={"Accept": "application/yaml"})
    assert response.status_code == 200
    import yaml
    data = yaml.safe_load(response.content)
    assert "components" in data
    assert "paths" in data
    assert data["openapi"].startswith("3.")

@pytest.mark.django_db
def test_returned_schema(client, subtests):
    response = client.get("/api/schema/", headers={"Accept": "application/json"})
    assert response.status_code == 200
    data = json.loads(response.content)
    assert "components" in data
    assert "paths" in data
    assert data["openapi"].startswith("3.")

    with subtests.test("get-assayplates-include-allowed-exclude-enum"):
        params = data["paths"]["/api/assayplates/"]["get"]["parameters"]

        allowed, = (p["schema"] for p in params if p["name"] == "allowed" and p["in"] == "query")
        assert allowed["type"] == "array"
        assert allowed["items"]["type"] == "string"
        assert "pk" in allowed["items"]["enum"]
        assert "barcode" in allowed["items"]["enum"]
        assert "data_uploads" in allowed["items"]["enum"]
        assert "endpoint_info" in allowed["items"]["enum"]

        include, = (p["schema"] for p in params if p["name"] == "include" and p["in"] == "query")
        assert include["type"] == "array"
        assert include["items"]["type"] == "string"
        assert "pk" not in include["items"]["enum"]
        assert "barcode" not in include["items"]["enum"]
        assert "data_uploads" in include["items"]["enum"]
        assert "endpoint_info" in include["items"]["enum"]

        exclude, = (p["schema"] for p in params if p["name"] == "exclude" and p["in"] == "query")
        assert exclude["type"] == "array"
        assert exclude["items"]["type"] == "string"
        assert "pk" in exclude["items"]["enum"]
        assert "barcode" in exclude["items"]["enum"]
        assert "data_uploads" not in exclude["items"]["enum"]
        assert "endpoint_info" not in exclude["items"]["enum"]

    with subtests.test("experiment-curves-hooks-in-request-and-schema"):
        # serializer hook fields surface as regular, include-only properties
        response = client.get("/api/schema/", headers={"Accept": "application/json"})
        data = json.loads(response.content)
        exp_root = data["components"]["schemas"]["ExperimentRoot"]
        curves_info = exp_root["properties"]["curves_info"]
        assert curves_info["type"] == "array"
        assert curves_info["items"].get("type") == "object"
        assert "CurveInfoItem" in curves_info["items"].get("title", "")
        assert "curves_info" not in exp_root["required"]

        params = data["paths"]["/api/experiments/"]["get"]["parameters"]
        include, = (p["schema"] for p in params if p["name"] == "include" and p["in"] == "query")
        assert "curves_info" in include["items"]["enum"]
        assert "hit_curves" in include["items"]["enum"]

    with subtests.test("assayplate-experiment_num-inline-object-has-title"):
        assay_plate_root = data["components"]["schemas"]["AssayPlateRoot"]
        experiment_num = assay_plate_root["properties"]["experiment_num"]
        assert experiment_num["type"] == "array"
        assert experiment_num["items"]["type"] == "object"
        # make sure code generators know how to name this type
        assert experiment_num["items"]["title"] == "ExperimentNum"
        # make sure our Annotated documentation hack works
        assert experiment_num["items"]["properties"]["id"]["type"] == "integer"
        assert experiment_num["items"]["properties"]["id"]["description"] == "Experiment ID"
        assert experiment_num["items"]["properties"]["plate_num"]["type"] == "integer"
        assert experiment_num["items"]["properties"]["plate_num"]["description"] == "Plate number in this experiment"
