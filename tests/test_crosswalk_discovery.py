"""Derived capabilities and descriptive notes stay separate from execution warnings."""

import pytest
from conftest import ROOT

from mts.core.exceptions import TransformationError
from mts.core.models import TransformationRequest


def test_clean_crosswalk_definition(client):
    items = client.get("/api/v1/crosswalks").json()["crosswalks"]
    assert {c["id"] for c in items} == {
        "datacite-to-dc",
        "datacite-to-dc-demo",
        "dc-to-datacite",
        "datacite-4.7-to-dc",
        "dc-to-datacite-4.7",
    }
    for c in items:
        assert c["description"].strip()
        assert "input_format" not in c and "output_format" not in c
        assert "warnings" not in c and c["notes"]
        expected_inputs = (
            ["xml"] if c["source_schema"] == "datacite-4.7" else ["json", "xml"]
        )
        assert c["supported_input_formats"] == expected_inputs
        expected_outputs = (
            ["xml"] if c["target_schema"] == "datacite-4.7" else ["json", "xml"]
        )
        assert c["supported_output_formats"] == expected_outputs


def test_asymmetric_support(service):
    mapping = service.catalog.crosswalks[0]
    service.catalog.converters = [
        c
        for c in service.catalog.converters
        if not (c.schema == "oai-dc" and c.output_format == "json")
    ]
    supported = service.catalog.supported_formats(mapping)
    assert supported["supported_input_formats"] == ["json", "xml"]
    assert supported["supported_output_formats"] == ["xml"]


def test_no_converters_means_xml_only(service):
    service.catalog.converters = []
    assert service.catalog.supported_formats(service.catalog.crosswalks[0]) == {
        "supported_input_formats": ["xml"],
        "supported_output_formats": ["xml"],
    }


def test_notes_do_not_make_warnings(service):
    result = service.transform(
        TransformationRequest(
            (ROOT / "examples/inputs/dublincore.xml").read_text(),
            "oai-dc",
            "datacite-4.1",
            crosswalk_id="dc-to-datacite",
        )
    )
    assert result.report["status"] == "success"
    assert result.report["warnings"] == []
    assert result.report["crosswalk"]["notes"]


def test_runtime_warning_still_reported(service, metadata):
    result = service.transform(
        TransformationRequest(
            metadata,
            "datacite-4.1",
            "oai-dc",
            crosswalk_id="datacite-to-dc",
            output_format="json",
        )
    )
    assert result.report["status"] == "success_with_warnings"
    assert any("Language annotations" in w for w in result.report["warnings"])
    assert not any("Maps identifier" in w for w in result.report["warnings"])


@pytest.mark.parametrize(
    "inf,out", [("xml", "xml"), ("xml", "json"), ("json", "xml"), ("json", "json")]
)
def test_every_advertised_pair(client, inf, out):
    for c in client.get("/api/v1/crosswalks").json()["crosswalks"]:
        if (
            inf not in c["supported_input_formats"]
            or out not in c["supported_output_formats"]
        ):
            continue
        stem = {
            "datacite-4.1": "datacite",
            "datacite-4.7": "datacite-full-4.7",
            "oai-dc": "dublincore",
        }[c["source_schema"]]
        response = client.post(
            "/api/v1/transform",
            json={
                "metadata": (ROOT / f"examples/inputs/{stem}.{inf}").read_text(),
                "source_schema": c["source_schema"],
                "target_schema": c["target_schema"],
                "crosswalk_id": c["id"],
                "input_format": inf,
                "output_format": out,
            },
        )
        assert response.status_code == 200, response.json()


def resolvable(catalog, source, target, input_format, output_format, crosswalk_id):
    """Whether the engine can plan this transformation (without running it)."""
    request = TransformationRequest(
        "<x/>", source, target, input_format, output_format, crosswalk_id
    )
    try:
        catalog.validate_request(request)
        if source == target and crosswalk_id is None:
            catalog.converter(source, input_format, output_format)
        else:
            crosswalk = catalog.select(request)
            catalog.converter(source, input_format, crosswalk.input_format)
            catalog.converter(target, crosswalk.output_format, output_format)
    except TransformationError:
        return False
    return True


def test_offered_formats_are_exactly_the_ones_that_work(service):
    catalog = service.catalog
    formats = sorted({f for s in catalog.schemas.values() for f in s["formats"]})
    for source in catalog.schemas:
        for target in catalog.target_schemas(source):
            crosswalks = catalog.crosswalks_between(source, target)
            ids = [c.id for c in crosswalks] or [None]  # None: same schema
            for crosswalk_id in ids:
                inputs = catalog.input_formats(source, target, crosswalk_id)
                for input_format in formats:
                    outputs = catalog.output_formats(
                        source, target, input_format, crosswalk_id
                    )
                    for output_format in formats:
                        offered = input_format in inputs and output_format in outputs
                        works = resolvable(
                            catalog,
                            source,
                            target,
                            input_format,
                            output_format,
                            crosswalk_id,
                        )
                        assert offered == works, (
                            source,
                            target,
                            input_format,
                            output_format,
                        )


def test_a_format_without_converter_is_not_offered(service):
    # Without its converters oai-dc can only take part as XML, in and out, even
    # though the schema also has a JSON form. Independent of which schemas ship
    # with JSON converters (today datacite-4.7 has none).
    catalog = service.catalog
    catalog.converters = [c for c in catalog.converters if c.schema != "oai-dc"]
    assert catalog.input_formats("oai-dc", "datacite-4.1") == ["xml"]
    assert catalog.output_formats("datacite-4.1", "oai-dc", "xml") == ["xml"]
    assert catalog.output_formats("oai-dc", "oai-dc", "xml") == ["xml"]


def test_same_schema_outputs_follow_the_input(service):
    catalog = service.catalog
    assert catalog.input_formats("oai-dc", "oai-dc") == ["json", "xml"]
    assert catalog.output_formats("oai-dc", "oai-dc", "xml") == ["json", "xml"]
    service.catalog.converters = []
    assert catalog.output_formats("oai-dc", "oai-dc", "xml") == ["xml"]
