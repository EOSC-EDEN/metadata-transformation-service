"""Check that the 4.7 report follows the branches taken for the supplied record."""

from typing import get_args

from conftest import CROSSWALK_IDS, ROOT

from mts.api.schemas import FieldMapping
from mts.core.transformation import FIELD_OUTCOMES


def report(client, filename, output_format="xml", source_schema="datacite-4.7"):
    response = client.post(
        "/api/v1/transform",
        json={
            "metadata": (ROOT / "examples/inputs" / filename).read_text(),
            "source_schema": source_schema,
            "target_schema": "oai-dc",
            "crosswalk_id": CROSSWALK_IDS[source_schema, "oai-dc"],
            "output_format": output_format,
        },
    )
    assert response.status_code == 200
    return response.json()["report"]


def test_full_example_reports_actual_branches(client):
    result = report(client, "datacite-full-4.7.xml")
    counts = {
        (r["source"], r["target"], r["outcome"]): r["count"]
        for r in result["field_mappings"]
    }
    assert counts["contributors/contributor/@contributorType", None, "omitted"] == 22
    assert counts["titles/title/@titleType", None, "omitted"] == 3
    assert counts["titles/title/@xml:lang", "dc:title/@xml:lang", "mapped"] == 4
    related = "relatedIdentifiers/relatedIdentifier"
    assert counts[related, "dc:source", "mapped"] == 1
    assert counts[related, "dc:relation", "mapped"] == 40
    assert (
        counts["fundingReferences/fundingReference", "dc:description", "flattened"] == 1
    )
    assert result["status"] == "success_with_warnings"


def test_minimal_example_only_reports_present_fields(client):
    rows = report(client, "datacite.xml")["field_mappings"]
    assert rows
    assert all("contributor" not in row["source"] for row in rows)
    assert all("funding" not in row["source"] for row in rows)
    assert all(row["count"] > 0 for row in rows)


def test_conversion_warnings_are_preserved(client):
    result = report(client, "datacite-full-4.7.xml", "json")
    assert result["field_mappings"]
    assert any("Language annotations" in warning for warning in result["warnings"])


def test_shared_fields_map_identically_across_versions(client):
    fixture = (
        (ROOT / "examples/inputs/datacite.xml")
        .read_text()
        .replace(
            "</resource>",
            "<subjects><subject>Salinity</subject></subjects></resource>",
        )
    )
    results = []
    for schema in ("datacite-4.1", "datacite-4.7"):
        response = client.post(
            "/api/v1/transform",
            json={
                "metadata": fixture,
                "source_schema": schema,
                "target_schema": "oai-dc",
                "crosswalk_id": CROSSWALK_IDS[schema, "oai-dc"],
            },
        )
        assert response.status_code == 200
        results.append(response.json())
    assert "<dc:subject>Salinity</dc:subject>" in results[0]["metadata"]
    assert results[0]["metadata"] == results[1]["metadata"]
    assert (
        results[0]["report"]["field_mappings"] == results[1]["report"]["field_mappings"]
    )


def test_summary_counts_the_field_mappings(client):
    result = report(client, "datacite-full-4.7.xml")
    assert result["field_summary"] == {
        "mapped": 27,
        "normalized": 2,
        "flattened": 18,
        "omitted": 66,
        "unsupported": None,
    }
    assert sum(v for v in result["field_summary"].values() if v) == len(
        result["field_mappings"]
    )


def test_core_outcomes_match_the_api():
    assert get_args(FieldMapping.model_fields["outcome"].annotation) == FIELD_OUTCOMES
