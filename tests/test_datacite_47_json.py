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
REQUIRED = ("doi", "creators", "titles", "publisher", "publicationYear", "types")
RECOMMENDED = (
    "subjects",
    "contributors",
    "dates",
    "relatedIdentifiers",
    "descriptions",
    "geoLocations",
)
OTHER = (
    "language",
    "alternateIdentifiers",
    "sizes",
    "formats",
    "version",
    "rightsList",
    "fundingReferences",
    "relatedItems",
)
COVERED = REQUIRED + RECOMMENDED + OTHER
# The properties in which the two sides of Invenio's full example describe the same.
INVENIO_AGREES = REQUIRED + (
    "relatedIdentifiers",
    "descriptions",
    "geoLocations",
    "language",
    "alternateIdentifiers",
    "sizes",
    "formats",
    "version",
    "fundingReferences",
)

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
POINT = {"pointLongitude": 4.9, "pointLatitude": 52.37}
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


def test_full_example_converts_both_ways(service):
    """DataCite's full 4.7 example and its JSON counterpart."""
    xml = FULL.read_text()
    expected = json.loads(FULL.with_suffix(".json").read_text())
    as_json = convert(service, xml, "xml", "json").metadata
    assert json.loads(as_json) == expected
    back = convert(service, FULL.with_suffix(".json").read_text(), "json", "xml")
    assert semantic_xml(back.metadata) == semantic_xml(xml)
    assert back.report["warnings"] == []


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


def test_every_property_is_covered():
    properties = {etree.QName(e).localname for e in etree.parse(FULL).getroot()}
    assert properties == {XML_NAMES.get(p, p) for p in COVERED}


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
        {"contributors": [{"name": "Example"}]},
        {"contributors": [{"contributorType": "Editor", "name": ""}]},
        {"dates": [{"date": "2026"}]},
        {"relatedIdentifiers": [{"relatedIdentifier": "x", "relationType": "Cites"}]},
        {"descriptions": [{"description": "Example", "descriptionType": "Summary"}]},
        {"geoLocations": [{"geoLocationPoint": {"pointLongitude": 5}}]},
        {"geoLocations": [{"geoLocationPoint": POINT | {"pointLatitude": 91}}]},
        {"geoLocations": [{"geoLocationPolygon": [{"polygonPoint": POINT}] * 3}]},
        {
            "geoLocations": [
                {
                    "geoLocationPolygon": [{"polygonPoint": POINT}] * 4
                    + [{"inPolygonPoint": POINT}] * 2
                }
            ]
        },
        {"language": "en_GB"},
        {"alternateIdentifiers": [{"alternateIdentifier": "12345"}]},
        {"fundingReferences": [{"funderName": ""}]},
        {"fundingReferences": [{"funderName": "Example", "funderIdentifier": "x"}]},
        {"relatedItems": [{"relationType": "Cites"}]},
        {
            "relatedItems": [
                {
                    "relatedItemType": "Text",
                    "relationType": "Cites",
                    "numberType": "Page",
                }
            ]
        },
    ],
    ids=str,
)
def test_json_schema_is_as_strict_as_the_xsd(service, change):
    record = json.loads((INPUTS / "datacite-4.7.json").read_text()) | change
    assert verdicts(service, "datacite-4.7", json.dumps(record), "json") == (
        False,
        False,
    )


def test_vocabulary_of_datacite_4_6_and_4_7(service):
    record = json.loads((INPUTS / "datacite-4.7.json").read_text()) | {
        "types": {"resourceTypeGeneral": "Poster"},
        "contributors": [{"contributorType": "Translator", "name": "Example"}],
        "dates": [{"date": "2026", "dateType": "Coverage"}],
        "relatedIdentifiers": [
            {
                "relatedIdentifier": "https://example.org/raid",
                "relatedIdentifierType": "RAiD",
                "relationType": "HasTranslation",
                "resourceTypeGeneral": "Project",
            },
            {
                "relatedIdentifier": "10.1234/other",
                "relatedIdentifierType": "DOI",
                "relationType": "Other",
                "relationTypeInformation": "Was inspired by",
            },
        ],
    }
    assert verdicts(service, "datacite-4.7", json.dumps(record), "json") == (True, True)


def test_line_breaks_in_descriptions(service):
    xml = FULL.read_text().replace(">Example Abstract<", ">First line<br/>Second line<")
    record = json.loads(convert(service, keep(xml, COVERED), "xml", "json").metadata)
    assert record["descriptions"][0]["description"] == "First line\nSecond line"
    back = convert(service, json.dumps(record), "json", "xml").metadata
    assert "First line<br/>Second line" in back


def test_whitespace_in_descriptions_is_one_space(service):
    xml = FULL.read_text().replace(
        ">Example Abstract<", ">\n    Spread over\n    two lines\n  <"
    )
    record = json.loads(convert(service, keep(xml, COVERED), "xml", "json").metadata)
    assert record["descriptions"][0]["description"] == "Spread over two lines"


def test_one_point_per_location(service):
    point = (
        "<geoLocationPoint><pointLongitude>1</pointLongitude>"
        "<pointLatitude>2</pointLatitude></geoLocationPoint>"
    )
    xml = keep(FULL.read_text(), COVERED).replace(
        "<geoLocationPlace>", point + "<geoLocationPlace>", 1
    )
    with pytest.raises(
        TransformationError, match="one geoLocationPoint per geoLocation, not 2"
    ):
        convert(service, xml, "xml", "json")


def test_invenio_spelling_is_read_with_a_warning(service):
    record = json.loads((INPUTS / "datacite-4.7.json").read_text()) | {
        "subjects": [{"subject": "Example", "valueURI": "https://example.org/s"}],
        "fundingReferences": [
            {"funderName": "Example", "awardURI": "https://example.org/award"}
        ],
        "geoLocations": [
            {"geoLocationPoint": {"pointLongitude": "4.9", "pointLatitude": "52.37"}}
        ],
    }
    result = convert(service, json.dumps(record), "json", "xml")
    assert 'valueURI="https://example.org/s"' in result.metadata
    assert "<pointLatitude>52.37</pointLatitude>" in result.metadata
    assert 'awardURI="https://example.org/award"' in result.metadata
    assert len(result.report["warnings"]) == 3
    back = json.loads(convert(service, result.metadata, "xml", "json").metadata)
    assert back["subjects"] == [
        {"subject": "Example", "valueUri": "https://example.org/s"}
    ]
    assert back["fundingReferences"] == [
        {"funderName": "Example", "awardUri": "https://example.org/award"}
    ]
    assert back["geoLocations"][0]["geoLocationPoint"] == {
        "pointLongitude": 4.9,
        "pointLatitude": 52.37,
    }


def test_related_item_identifier_holds_its_attributes(service):
    """As DataCite writes it: the scheme attributes in the identifier's object."""
    record = json.loads((INPUTS / "datacite-4.7.json").read_text()) | {
        "relatedItems": [
            {
                "relatedItemType": "Dataset",
                "relationType": "HasMetadata",
                "relatedItemIdentifier": {
                    "relatedItemIdentifier": "10.1234/example",
                    "relatedItemIdentifierType": "DOI",
                    "relatedMetadataScheme": "DDI-L",
                    "schemeURI": "https://ddialliance.org/",
                    "schemeType": "XSD",
                },
                "titles": [{"title": "Example"}],
            }
        ]
    }
    xml = convert(service, json.dumps(record), "json", "xml").metadata
    identifier = etree.fromstring(xml.encode()).find(".//{*}relatedItemIdentifier")
    assert identifier.get("schemeURI") == "https://ddialliance.org/"
    assert identifier.get("relatedMetadataScheme") == "DDI-L"
    back = json.loads(convert(service, xml, "xml", "json").metadata)
    assert back["relatedItems"] == record["relatedItems"]
    # Invenio's library puts them on the item, which the JSON Schema refuses.
    item = record["relatedItems"][0]
    item |= {"schemeUri": item["relatedItemIdentifier"].pop("schemeURI")}
    valid, _ = verdicts(service, "datacite-4.7", json.dumps(record), "json")
    assert not valid


def test_empty_text_next_to_attributes_is_left_out(service):
    """The attributes alone bring the element back, so the JSON needs no empty text."""
    changes = {
        "fundingReferences": [
            {"funderName": "Example", "awardUri": "https://example.org/award"}
        ],
        "relatedItems": [
            {
                "relatedItemType": "Text",
                "relationType": "IsPublishedIn",
                "relatedItemIdentifier": {"relatedItemIdentifierType": "ISSN"},
                "titles": [{"title": "Example"}],
                "numberType": "Other",
            }
        ],
    }
    record = json.loads((INPUTS / "datacite-4.7.json").read_text()) | changes
    xml = convert(service, json.dumps(record), "json", "xml").metadata
    for element in ("awardNumber", "relatedItemIdentifier", "number"):
        assert etree.fromstring(xml.encode()).find(f".//{{*}}{element}").text is None
    back = json.loads(convert(service, xml, "xml", "json").metadata)
    assert {key: back[key] for key in changes} == changes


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


def test_invenio_related_item_example_converts_both_ways(service):
    """Invenio's related item example is one record on both sides."""
    stem = INVENIO / "datacite-example-relateditem1-v4"
    xml = stem.with_suffix(".xml").read_text()
    record = json.loads(stem.with_suffix(".json").read_text())
    to_xml = convert(service, json.dumps(record), "json", "xml")
    assert semantic_xml(to_xml.metadata)[2:] == semantic_xml(xml)[2:]
    assert all("REST API field" in w for w in to_xml.report["warnings"])
    to_json = json.loads(convert(service, xml, "xml", "json").metadata)
    # DOIs are case-insensitive, and Invenio writes the two in another case.
    assert to_json.pop("doi").lower() == record.pop("doi")
    rest = ("prefix", "suffix", "url", "container")
    assert to_json == without_empty_lists(
        {k: v for k, v in record.items() if k not in rest}
    )


def test_invenio_full_example_converts_as_is(service):
    """Warnings only for the fields that exist only in the REST API."""
    record = (INVENIO / "datacite-v4.5-full-example.json").read_text()
    result = convert(service, record, "json", "xml")
    assert result.report["warnings"] == [
        f"Ignored the DataCite REST API field {field}: it has no place in the XML."
        for field in ("prefix", "suffix", "container", "url")
    ]
    xml = (INVENIO / "datacite-v4.5-full-example.xml").read_text()
    assert convert(service, xml, "xml", "json").report["warnings"] == []
