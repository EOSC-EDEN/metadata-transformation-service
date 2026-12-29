"""A schema with a JSON and an XML form gives a record the same verdict in both."""

import pytest
from conftest import ROOT, verdicts

RECORDS = ROOT / "tests/records"
# DataCite 4.1's JSON is the minimal example profile of six properties, so most
# valid 4.1 XML has no JSON form to compare with.
EXCLUDED = {"datacite-4.1"}


def test_every_schema_with_both_formats_has_records(service):
    for schema_id, schema in service.catalog.schemas.items():
        if {"json", "xml"} <= set(schema["formats"]) and schema_id not in EXCLUDED:
            for verdict in ("valid", "invalid"):
                assert any((RECORDS / schema_id / verdict).glob("*")), (
                    f"{schema_id} has no {verdict} records"
                )


@pytest.mark.parametrize(
    "path",
    sorted(p for p in RECORDS.glob("*/*/*") if p.suffix in (".json", ".xml")),
    ids=lambda p: str(p.relative_to(RECORDS)),
)
def test_json_schema_and_xsd_agree(service, path):
    schema_id, verdict = path.parts[-3], path.parts[-2]
    valid = verdict == "valid"
    assert verdicts(service, schema_id, path.read_text(), path.suffix[1:]) == (
        valid,
        valid,
    )
