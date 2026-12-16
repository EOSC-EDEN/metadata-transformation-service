"""The web interface: form, transformation, errors, report and download."""

from dataclasses import replace
from pathlib import Path
from urllib.parse import unquote

import lxml.html
import pytest
from conftest import ROOT
from fastapi.testclient import TestClient

from mts.api import create_app
from mts.config import Config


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
    sources = doc.xpath("//select[@name='source_schema']/option/@value")
    assert sources == sorted(catalog.schemas)
    # The targets are filtered for the first source (step 13).
    targets = doc.xpath("//select[@name='target_schema']/option/@value")
    assert targets == ["datacite-4.1", "oai-dc"]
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
    assert "/target-schemas" not in paths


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


# Step 3: errors


@pytest.mark.parametrize(
    ("metadata", "files"),
    [("", None), ("<x/>", {"file": ("a.xml", b"<x/>", "application/xml")})],
    ids=["neither", "both"],
)
def test_exactly_one_record(client, metadata, files):
    response = client.post("/", data=form_data(metadata=metadata), files=files)
    assert response.status_code == 400
    assert "one of the two" in page(response).xpath("string(//div[@role='alert'])")


def test_invalid_record_shows_the_stage(client, metadata):
    broken = metadata.replace("titles>", "titlez>")
    response = client.post("/", data=form_data(metadata=broken))
    assert response.status_code == 422
    alert = page(response).xpath("string(//div[@role='alert'])")
    assert "source_validation" in alert
    assert "titlez" in alert


def test_unknown_schema_is_a_form_error(client, metadata):
    response = client.post("/", data=form_data(metadata=metadata, target_schema="nope"))
    assert response.status_code == 400


def test_oversized_request_is_a_page(config):
    small = TestClient(create_app(replace(config, max_request_bytes=100)))
    response = small.post("/", data=form_data(metadata="x" * 200))
    assert response.status_code == 413
    assert response.headers["content-type"].startswith("text/html")
    api = small.post("/api/v1/transform", json={"metadata": "x" * 200})
    assert api.json()["error"]["code"] == "413"


def test_pasted_markup_is_escaped(client):
    record = '<script>alert("x")</script>'
    data = form_data(source_schema="oai-dc", target_schema="oai-dc", metadata=record)
    response = client.post("/", data=data)
    assert "<script>alert" not in response.text
    assert page(response).xpath("//textarea[@name='metadata']/text()") == [record]


# Step 4: report and download


def test_report_and_download(client, metadata):
    doc = page(client.post("/", data=form_data(metadata=metadata)))
    link = doc.xpath("//a[@download]")[0]
    assert link.get("download") == "datacite-4.1-to-oai-dc.xml"
    href = link.get("href")
    assert href.startswith("data:application/xml;charset=utf-8,")
    assert "dc:title" in unquote(href.split(",", 1)[1])
    assert doc.xpath("//details/summary[text()='Report details']")
    assert doc.xpath("//h3[text()='Field mappings']")


# Step 6: htmx


def test_htmx_gets_only_the_result(client, metadata):
    headers = {"HX-Request": "true"}
    response = client.post("/", data=form_data(metadata=metadata), headers=headers)
    assert response.status_code == 200
    assert "<html" not in response.text
    assert page(response).xpath("//a[@download]")


def test_htmx_error_is_a_fragment_with_its_status(client):
    headers = {"HX-Request": "true"}
    response = client.post("/", data=form_data(), headers=headers)
    assert response.status_code == 400
    assert "<form" not in response.text


def test_htmx_script_is_local(client):
    doc = page(client.get("/"))
    assert doc.xpath("//script/@src") == ["/static/htmx.min.js"]
    assert client.get("/static/htmx.min.js").status_code == 200


# Step 9: optional install


def test_without_the_web_extra_only_the_api_is_served(monkeypatch, config):
    monkeypatch.setattr("mts.api.web_extra_installed", lambda: False)
    client = TestClient(create_app(config))
    assert client.get("/").status_code == 404
    assert client.get("/static/style.css").status_code == 404
    assert client.get("/api/v1/schemas").status_code == 200


def test_without_the_web_extra_a_large_body_on_root_gets_json(monkeypatch, config):
    monkeypatch.setattr("mts.api.web_extra_installed", lambda: False)
    small = replace(config, max_request_bytes=10)
    response = TestClient(create_app(small)).post("/", content=b"x" * 11)
    assert response.status_code == 413
    assert response.headers["content-type"] == "application/json"


# Step 7: intro


def test_intro_links_to_the_tutorial(client):
    doc = page(client.get("/"))
    links = doc.xpath("//section[contains(@class, 'intro')]//a/@href")
    assert links == [
        "https://eosc-eden.github.io/metadata-transformation-service/tutorials/web-interface/"
    ]


# Step 12: footer and documentation URL


def test_footer_text_by_default(client):
    note = page(client.get("/")).xpath("//footer/p[@class='footer-note']/text()")
    assert note == ["This project has received support from the EOSC EU Node"]


def test_empty_footer_text_hides_the_line(config):
    response = TestClient(create_app(replace(config, footer_text=""))).get("/")
    assert not page(response).xpath("//footer/p")


def test_docs_url_sets_the_footer_and_tutorial_links(config):
    app = create_app(replace(config, docs_url="https://docs.example.org/mts"))
    doc = page(TestClient(app).get("/"))
    assert "https://docs.example.org/mts" in doc.xpath("//footer//a/@href")
    assert doc.xpath("//section[contains(@class, 'intro')]//a/@href") == [
        "https://docs.example.org/mts/tutorials/web-interface/"
    ]


def test_web_settings_from_the_environment(monkeypatch):
    monkeypatch.setenv("MTS_DOCS_URL", "https://docs.example.org/")
    monkeypatch.setenv("MTS_FOOTER_TEXT", "")
    monkeypatch.setenv("MTS_DOCS_DIR", "/app/site")
    config = Config.from_env()
    assert config.docs_url == "https://docs.example.org/"
    assert config.footer_text == ""  # empty hides the line
    assert config.docs_dir == Path("/app/site")
    # Empty means the default for the docs URL, and no directory for the docs.
    monkeypatch.setenv("MTS_DOCS_URL", "")
    monkeypatch.setenv("MTS_DOCS_DIR", "")
    config = Config.from_env()
    assert config.docs_url.startswith("https://eosc-eden.github.io/")
    assert config.docs_dir is None


# Step 13: target schemas


def options(element, name):
    return element.xpath(f"//select[@name='{name}']/option/@value")


def test_target_schemas_are_the_source_and_its_crosswalk_targets(client):
    pairs = {
        (c["source_schema"], c["target_schema"])
        for c in client.get("/api/v1/crosswalks").json()["crosswalks"]
    }
    for source in options(page(client.get("/")), "source_schema"):
        response = client.get("/target-schemas", params={"source_schema": source})
        assert response.status_code == 200
        expected = {source} | {t for s, t in pairs if s == source}
        assert options(page(response), "target_schema") == sorted(expected)


def test_chosen_target_is_kept_when_still_valid(client):
    params = {"source_schema": "oai-dc", "target_schema": "datacite-4.7"}
    doc = page(client.get("/target-schemas", params=params))
    assert doc.xpath("//option[@selected]/@value") == ["datacite-4.7"]


def test_after_a_post_targets_follow_the_posted_source(client):
    response = client.post(
        "/", data=form_data(source_schema="oai-dc", target_schema="datacite-4.1")
    )
    assert options(page(response), "target_schema") == [
        "datacite-4.1",
        "datacite-4.7",
        "oai-dc",
    ]


def test_source_select_loads_the_targets(client):
    select = page(client.get("/")).xpath("//select[@name='source_schema']")[0]
    assert select.get("hx-get") == "/target-schemas"
    assert select.get("hx-target") == "#target-schema"


# Step 14: serve the built documentation


@pytest.fixture
def docs_site(tmp_path):
    (tmp_path / "index.html").write_text("<h1>MTS docs</h1>")
    (tmp_path / "404.html").write_text("<h1>Not found</h1>")
    page_dir = tmp_path / "tutorials" / "web-interface"
    page_dir.mkdir(parents=True)
    (page_dir / "index.html").write_text("<h1>Tutorial</h1>")
    return tmp_path


def test_documentation_is_not_served_by_default(client):
    assert client.get("/documentation/").status_code == 404


def test_documentation_is_served_from_docs_dir(config, docs_site):
    client = TestClient(create_app(replace(config, docs_dir=docs_site)))
    assert "MTS docs" in client.get("/documentation/").text
    assert "Tutorial" in client.get("/documentation/tutorials/web-interface/").text
    missing = client.get("/documentation/nope/")
    assert missing.status_code == 404
    assert "Not found" in missing.text


def test_documentation_without_the_web_extra(monkeypatch, config, docs_site):
    monkeypatch.setattr("mts.api.web_extra_installed", lambda: False)
    client = TestClient(create_app(replace(config, docs_dir=docs_site)))
    assert client.get("/documentation/").status_code == 200


def test_missing_docs_dir_fails_at_startup(config, tmp_path):
    with pytest.raises(RuntimeError):
        create_app(replace(config, docs_dir=tmp_path / "missing"))


# Layout improvement, step 2: upload first


def test_file_input_is_the_drop_zone(client):
    doc = page(client.get("/"))
    upload = doc.xpath("//input[@type='file'][@name='file']")[0]
    assert upload.xpath("ancestor::label[@class='dropzone']")
    assert "files[0]" in upload.get("hx-on:change")


def test_paste_field_is_folded(client):
    paste = page(client.get("/")).xpath("//details[@class='paste']")[0]
    assert paste.get("open") is None
    assert paste.xpath(".//textarea[@name='metadata']")


def test_paste_field_opens_when_text_was_sent(client):
    response = client.post("/", data=form_data(metadata="<x/>"))
    paste = page(response).xpath("//details[@class='paste']")[0]
    assert paste.get("open") is not None


# Layout improvement, step 4: what was not transformed


def test_totals_are_shown_above_the_output(client):
    record = (ROOT / "examples/inputs/datacite-full-4.7.xml").read_text()
    data = form_data(source_schema="datacite-4.7", metadata=record)
    doc = page(client.post("/", data=data))
    totals = doc.xpath("//p[@class='field-summary']")[0]
    assert totals.xpath("span/text()") == [
        "27 mapped",
        "2 normalized",
        "18 flattened",
        "66 omitted",
        "unsupported: not checked yet",
    ]
    assert totals.xpath("small/text()") == ["See Report details for more."]
    assert totals.xpath("following-sibling::div[@class='preview-header']")
    report = totals.xpath("following-sibling::details[1]")[0]
    assert report.xpath("summary/text()") == ["Report details"]
    assert report.get("open") is None
    assert report.xpath(".//td[@class='outcome-omitted']")


def test_no_totals_without_field_mappings(client):
    record = (ROOT / "examples/inputs/dublincore.xml").read_text()
    data = form_data(
        source_schema="oai-dc", target_schema="datacite-4.7", metadata=record
    )
    doc = page(client.post("/", data=data))
    assert not doc.xpath("//p[@class='field-summary']")
