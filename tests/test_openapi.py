"""The generated OpenAPI document is valid and describes what clients use."""

import pytest
from openapi_spec_validator import validate

TRANSFORMS = ("/api/v1/transform", "/api/v1/transform/upload")


@pytest.fixture
def openapi(client):
    return client.get("/openapi.json").json()


def test_openapi_is_valid(openapi):
    validate(openapi)


def test_upload_is_multipart(openapi):
    body = openapi["paths"]["/api/v1/transform/upload"]["post"]["requestBody"]
    assert list(body["content"]) == ["multipart/form-data"]


@pytest.mark.parametrize("path", TRANSFORMS)
def test_transform_documents_mts_errors(openapi, path):
    responses = openapi["paths"][path]["post"]["responses"]
    assert set(responses) == {"200", "400", "413", "422", "500"}
    error = responses["400"]["content"]["application/json"]["schema"]
    assert error == {"$ref": "#/components/schemas/ErrorResponse"}


def test_no_fastapi_validation_error(openapi):
    assert "HTTPValidationError" not in openapi["components"]["schemas"]


def test_documented_example_transforms(client, openapi):
    """What Swagger prefills for the JSON operation must work when sent."""
    fields = openapi["components"]["schemas"]["TransformBody"]["properties"]
    body = {name: f["examples"][0] for name, f in fields.items() if "examples" in f}
    assert client.post("/api/v1/transform", json=body).status_code == 200
