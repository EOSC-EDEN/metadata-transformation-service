"""DataCite 4.7 as JSON: DataCite's own JSON, as InvenioRDM exports it."""

import json

import pytest
from conftest import CROSSWALK_IDS, ROOT, verdicts
from lxml import etree

from mts.core.exceptions import TransformationError
from mts.core.models import TransformationRequest

INPUTS = ROOT / "examples/inputs"
FULL = INPUTS / "datacite-full-4.7.xml"
INVENIO = ROOT / "tests/data/invenio"

# The properties the converters cover, as JSON keys.
COVERED = ("doi", "creators", "titles", "publisher", "publicationYear", "types")
# The properties in which the two sides of Invenio's full example describe the same.
INVENIO_AGREES = COVERED

XML_NAMES = {"doi": "identifier", "types": "resourceType"}
COORDINATES = {
    "pointLongitude",
    "pointLatitude",
    "westBoundLongitude",
    "eastBoundLongitude",
    "southBoundLatitude",
    "northBoundLatitude",
}
XSI = "{http://www.w3.org/2001/XMLSchema-instance}"
SCHEMA_VERSION = {"schemaVersion": "http://datacite.org/schema/kernel-4"}


def convert(service, text, input_format, output_format):
    """Convert a 4.7 record between XML and JSON, validated on both sides."""
    request = TransformationRequest(
        text,
        "datacite-4.7",
        "datacite-4.7",
        input_format=input_format,
        output_format=output_format,
    )
    return service.transform(request)


def semantic_xml(text):
    """Elements with their attributes and text, ignoring whitespace and comments.

    xsi:schemaLocation is only a hint for validators and has no place in the JSON.
    Coordinates compare as numbers: 41.090 comes back as 41.09.
    """
    return [
        (
            n.tag,
            {k: v for k, v in n.attrib.items() if not k.startswith(XSI)},
            float(n.text)
            if etree.QName(n).localname in COORDINATES
            else (n.text or "").strip(),
        )
        for n in etree.fromstring(text.encode()).iter()
        if isinstance(n.tag, str)
    ]


def keep(xml, properties):
    """The XML record with only these properties (given as JSON keys)."""
    root = etree.fromstring(xml.encode())
    names = {XML_NAMES.get(p, p) for p in properties}
    for element in list(root):
        if etree.QName(element).localname not in names:
            root.remove(element)
    return etree.tostring(root, encoding="unicode")


def without_empty_lists(value):
    """InvenioRDM writes empty lists ("affiliation": []); the XML has nothing there."""
    if isinstance(value, dict):
        return {k: without_empty_lists(v) for k, v in value.items() if v != []}
    if isinstance(value, list):
        return [without_empty_lists(v) for v in value]
    return value


def test_example_pair_converts_both_ways(service):
    xml = (INPUTS / "datacite-4.7.xml").read_text()
    expected = json.loads((INPUTS / "datacite-4.7.json").read_text())
    as_json = convert(service, xml, "xml", "json").metadata
    assert json.loads(as_json) == expected | SCHEMA_VERSION
    back = convert(service, as_json, "json", "xml").metadata
    assert semantic_xml(back) == semantic_xml(xml)


def test_covered_properties_round_trip(service):
    xml = keep(FULL.read_text(), COVERED)
    as_json = convert(service, xml, "xml", "json").metadata
    assert set(json.loads(as_json)) == set(COVERED) | set(SCHEMA_VERSION)
    back = convert(service, as_json, "json", "xml").metadata
    assert semantic_xml(back) == semantic_xml(xml)


@pytest.mark.parametrize(
    ("source", "target"),
    [
        ("datacite-4.7", "datacite-4.7"),
        ("datacite-4.7", "oai-dc"),
        ("oai-dc", "datacite-4.7"),
    ],
)
@pytest.mark.parametrize(
    ("inf", "out"), [("json", "xml"), ("json", "json"), ("xml", "json")]
)
def test_json_in_every_combination(client, source, target, inf, out):
    stem = "datacite-4.7" if source == "datacite-4.7" else "dublincore"
    response = client.post(
        "/api/v1/transform",
        json={
            "metadata": (INPUTS / f"{stem}.{inf}").read_text(),
            "source_schema": source,
            "target_schema": target,
            "crosswalk_id": CROSSWALK_IDS.get((source, target)),
            "input_format": inf,
            "output_format": out,
        },
    )
    assert response.status_code == 200, response.json()
    if out == "json":
        assert json.loads(response.json()["metadata"])


def test_rest_api_fields_are_ignored_with_a_warning(service):
    record = json.loads((INPUTS / "datacite-4.7.json").read_text())
    record |= {
        "prefix": "10.1234",
        "suffix": "MTS-EXAMPLE-4.7",
        "url": "https://example.org/dataset",
        "event": "publish",
        "container": {"type": "DataRepository", "title": "Example"},
    }
    result = convert(service, json.dumps(record), "json", "xml")
    assert semantic_xml(result.metadata) == semantic_xml(
        (INPUTS / "datacite-4.7.xml").read_text()
    )
    ignored = [w for w in result.report["warnings"] if "REST API field" in w]
    assert len(ignored) == 5


def test_prefix_and_suffix_must_match_doi(service):
    record = json.loads((INPUTS / "datacite-4.7.json").read_text())
    record |= {"prefix": "10.1234", "suffix": "another-dataset"}
    with pytest.raises(TransformationError, match="don't match doi"):
        convert(service, json.dumps(record), "json", "xml")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            ('identifierType="DOI"', 'identifierType="Handle"'),
            "only a DOI as identifier, not Handle",
        ),
        (
            ("<givenName>", '<givenName type="nickname">'),
            "creators/creator/givenName/@type",
        ),
    ],
)
def test_xml_that_json_cannot_hold_is_named(service, change, message):
    xml = (INPUTS / "datacite-4.7.xml").read_text().replace(*change, 1)
    with pytest.raises(TransformationError, match=message) as err:
        convert(service, xml, "xml", "json")
    assert err.value.stage == "output_conversion"


def test_properties_not_covered_yet_are_named(service, client):
    with pytest.raises(TransformationError, match="resource/subjects"):
        convert(service, FULL.read_text(), "xml", "json")
    record = json.loads((INPUTS / "datacite-4.7.json").read_text())
    record["subjects"] = [{"subject": "Example Subject"}]
    response = client.post(
        "/api/v1/transform",
        json={
            "metadata": json.dumps(record),
            "source_schema": "datacite-4.7",
            "target_schema": "datacite-4.7",
            "input_format": "json",
            "output_format": "xml",
        },
    )
    assert response.status_code == 422
    assert "'subjects' was unexpected" in response.json()["error"]["message"]


def test_json_schema_and_xsd_agree_on_the_examples(service):
    for fmt in ("xml", "json"):
        text = (INPUTS / f"datacite-4.7.{fmt}").read_text()
        assert verdicts(service, "datacite-4.7", text, fmt) == (True, True)


@pytest.mark.parametrize(
    "change",
    [
        {"publicationYear": "26"},
        {"types": {"resourceTypeGeneral": "Thesis"}},
        {"titles": []},
        {"publisher": {"name": ""}},
        {"doi": ""},
        {"creators": [{"name": "Example", "nameType": "Robot"}]},
        {"creators": [{"name": "Example", "lang": "not a language"}]},
    ],
    ids=str,
)
def test_json_schema_is_as_strict_as_the_xsd(service, change):
    record = json.loads((INPUTS / "datacite-4.7.json").read_text()) | change
    assert verdicts(service, "datacite-4.7", json.dumps(record), "json") == (
        False,
        False,
    )


def test_invenio_example_converts_into_its_counterpart(service):
    """Each side of Invenio's full example converts into the other where they agree."""
    invenio = json.loads((INVENIO / "datacite-v4.5-full-example.json").read_text())
    record = {key: invenio[key] for key in INVENIO_AGREES}
    xml = keep((INVENIO / "datacite-v4.5-full-example.xml").read_text(), INVENIO_AGREES)

    to_xml = convert(service, json.dumps(record), "json", "xml").metadata
    to_json = json.loads(convert(service, xml, "xml", "json").metadata)
    # DOIs are case-insensitive, and Invenio writes the two in another case.
    assert to_json.pop("doi").lower() == record.pop("doi")
    assert to_json == without_empty_lists(record) | SCHEMA_VERSION
    # The same elements after the root and the identifier.
    assert semantic_xml(to_xml)[2:] == semantic_xml(xml)[2:]
