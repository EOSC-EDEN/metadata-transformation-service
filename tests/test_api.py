"""The API contract covers text, uploads, discovery, and transport failures."""

import json
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from mts.api import create_app

FIELDS = {
    "source_schema": "datacite-4.1",
    "target_schema": "oai-dc",
    "crosswalk_id": "datacite-to-dc",
}


@pytest.mark.parametrize(
    "path", ["/health", "/api/v1/schemas", "/api/v1/crosswalks", "/api/v1/capabilities"]
)
def test_discovery(client, path):
    assert client.get(path).status_code == 200


def test_text_and_upload_agree(client, metadata):
    text = client.post("/api/v1/transform", json={**FIELDS, "metadata": metadata})
    upload = client.post(
        "/api/v1/transform/upload",
        data=FIELDS,
        files={"file": ("record.xml", metadata.encode())},
    )
    assert text.status_code == upload.status_code == 200
    assert text.json() == upload.json()


@pytest.mark.parametrize("body", [None, [], {}, {"metadata": 42}, {"unknown": "value"}])
def test_invalid_fields(client, body):
    response = client.post("/api/v1/transform", json=body)
    assert response.status_code == 400
    assert "error" in response.json()


def test_invalid_xml(client):
    response = client.post(
        "/api/v1/transform",
        json={
            "metadata": "<bad>",
            "source_schema": "datacite-4.1",
            "target_schema": "oai-dc",
            "crosswalk_id": "datacite-to-dc",
        },
    )
    assert response.status_code == 422
    assert "metadata" not in response.json()


def test_transport_limit(config):
    client = TestClient(create_app(replace(config, max_request_bytes=100)))
    response = client.post(
        "/api/v1/transform",
        content="x" * 101,
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 413
    assert response.headers["content-type"] == "application/json"


def test_invalid_utf8(client):
    response = client.post(
        "/api/v1/transform/upload",
        data=FIELDS,
        files={"file": ("record.xml", b"\xff")},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_request"


def test_malformed_json(client):
    response = client.post(
        "/api/v1/transform", content="{", headers={"Content-Type": "application/json"}
    )
    assert response.status_code == 400
    assert response.headers["content-type"] == "application/json"


def test_unknown_path(client):
    response = client.get("/api/v1/unknown")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "404"


def test_wrong_method(client):
    response = client.post("/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "405"
    assert "GET" in response.headers["allow"]


def test_whitespace_metadata(client):
    response = client.post("/api/v1/transform", json={**FIELDS, "metadata": "   "})
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "metadata"


@pytest.mark.parametrize("crosswalk_id", [None, "absent"])
def test_crosswalk_id_is_required_between_schemas(client, metadata, crosswalk_id):
    body = {**FIELDS, "metadata": metadata, "crosswalk_id": crosswalk_id}
    if crosswalk_id == "absent":
        del body["crosswalk_id"]
    response = client.post("/api/v1/transform", json=body)
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "invalid_request"
    assert "crosswalk_id" in error["message"]


def test_same_schema_needs_no_crosswalk_id(client, metadata):
    body = {
        "source_schema": "datacite-4.1",
        "target_schema": "datacite-4.1",
        "output_format": "json",
        "metadata": metadata,
    }
    assert client.post("/api/v1/transform", json=body).status_code == 200


def test_wrong_content_type(client, metadata):
    response = client.post(
        "/api/v1/transform",
        content=json.dumps({**FIELDS, "metadata": metadata}),
        headers={"content-type": "text/plain"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "body"


def test_upload_rejects_unknown_field(client, metadata):
    response = client.post(
        "/api/v1/transform/upload",
        data={**FIELDS, "metadata": metadata},
        files={"file": ("record.xml", metadata.encode())},
    )
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "metadata"


def test_upload_needs_file(client):
    response = client.post("/api/v1/transform/upload", data=FIELDS)
    assert response.status_code == 400
    assert response.json()["error"]["details"][0]["field"] == "file"


def test_upload_empty_file(client):
    response = client.post(
        "/api/v1/transform/upload", data=FIELDS, files={"file": ("record.xml", b"  ")}
    )
    assert response.status_code == 400


def test_multipart_on_json_operation(client, metadata):
    response = client.post(
        "/api/v1/transform",
        data=FIELDS,
        files={"file": ("record.xml", metadata.encode())},
    )
    assert response.status_code == 400


def test_capabilities_list_input_methods_and_schemas(client):
    info = client.get("/api/v1/capabilities").json()
    assert info["input_methods"] == ["text", "upload"]
    assert info["schemas"] == client.get("/api/v1/schemas").json()["schemas"]
    assert info["max_metadata_bytes"] == 1_000_000


def test_capabilities_list_the_crosswalks(client):
    info = client.get("/api/v1/capabilities").json()
    crosswalks = client.get("/api/v1/crosswalks").json()["crosswalks"]
    assert info["crosswalks"] == crosswalks
    assert {"title", "is_default"} <= crosswalks[0].keys()
