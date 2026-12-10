"""The web interface: form, transformation, errors, report and download."""

import lxml.html
from conftest import ROOT


def page(response):
    return lxml.html.fromstring(response.text)


def form_data(**overrides):
    data = {
        "source_schema": "datacite-4.1",
        "target_schema": "oai-dc",
        "input_format": "xml",
        "output_format": "xml",
        "crosswalk_id": "",
        "metadata": "",
    }
    return data | overrides


# Step 1: the form


def test_form_offers_the_catalog(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    doc = page(response)
    schemas = doc.xpath("//select[@name='source_schema']/option/@value")
    assert {"datacite-4.1", "oai-dc"} <= set(schemas)
    assert doc.xpath("//select[@name='crosswalk_id']/option[1]/@value") == [""]
    assert doc.xpath("//form/@enctype") == ["multipart/form-data"]
    assert doc.xpath("//textarea[@name='metadata']")
    assert doc.xpath("//input[@type='file'][@name='file']")


def test_form_defaults_and_lists(client):
    doc = page(client.get("/"))
    for name in ("input_format", "output_format"):
        selected = f"//select[@name='{name}']/option[@selected]/@value"
        assert doc.xpath(selected) == ["xml"]
    catalog = client.app.state.service.catalog
    targets = doc.xpath("//select[@name='target_schema']/option/@value")
    assert targets == sorted(catalog.schemas)
    crosswalks = doc.xpath("//select[@name='crosswalk_id']/option/@value")
    assert crosswalks == ["", *(c.id for c in catalog.crosswalks)]


def test_every_field_has_a_label(client):
    doc = page(client.get("/"))
    fields = doc.xpath("//form//select | //form//textarea | //form//input")
    assert fields
    assert all(field.xpath("ancestor::label") for field in fields)


def test_footer_links(client):
    links = page(client.get("/")).xpath("//footer//a/@href")
    assert "/docs" in links
    assert len(links) == 3


def test_static_files_are_served(client):
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/logo-eden.svg").status_code == 200


def test_pages_are_not_in_the_openapi(client):
    paths = client.get("/openapi.json").json()["paths"]
    assert "/" not in paths


# Step 2: transform


def test_pasted_record_is_transformed(client, metadata):
    response = client.post("/", data=form_data(metadata=metadata))
    assert response.status_code == 200
    doc = page(response)
    assert doc.xpath("//span[contains(@class, 'badge')]/text()")[0].startswith(
        "Succeeded"
    )
    assert "dc:title" in doc.xpath("string(//pre[@class='preview'][1])")
    # The form keeps what was sent.
    assert doc.xpath("//select[@name='target_schema']/option[@selected]/@value") == [
        "oai-dc"
    ]


def test_uploaded_file_is_transformed(client):
    record = (ROOT / "examples/inputs/datacite.json").read_bytes()
    response = client.post(
        "/",
        data=form_data(input_format="json", output_format="json"),
        files={"file": ("datacite.json", record, "application/json")},
    )
    assert response.status_code == 200
