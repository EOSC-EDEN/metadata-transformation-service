"""Catalog boundary checks and stylesheet language inference."""

import json

import pytest

from mts.core.catalog import Catalog
from mts.core.engines.xslt import XsltEngine


def test_path_escape(service):
    with pytest.raises(ValueError):
        service.catalog.local_path("../README.md")


def test_language_inference_ignores_extension(tmp_path):
    path = tmp_path / "mapping.txt"
    path.write_text(
        '<xsl:stylesheet xmlns:xsl="http://www.w3.org/1999/XSL/Transform"'
        ' version="3.0"/>'
    )
    assert XsltEngine().accepts(path)
    path.write_text("<unrelated/>")
    assert not XsltEngine().accepts(path)


def write_catalog(root, schemas, crosswalks=()):
    """A catalog in root with the given schemas and crosswalks (one empty file each)."""
    (root / "schema.xsd").write_text("")
    (root / "map.xsl").write_text("")
    entries = [{"version": "1.0", "path": "map.xsl", **c} for c in crosswalks]
    (root / "catalog.json").write_text(
        json.dumps({"schemas": schemas, "crosswalks": entries})
    )


def schema(id, title, family=None, **extra):
    return {
        "id": id,
        "title": title,
        "family": family or id,
        "version": "1",
        "formats": {"xml": "schema.xsd"},
        **extra,
    }


def test_titles_are_listed(client):
    schemas = client.get("/api/v1/schemas").json()["schemas"]
    assert {s["id"]: s["title"] for s in schemas} == {
        "datacite-4.1": "DataCite",
        "datacite-4.7": "DataCite",
        "oai-dc": "Simple Dublin Core",
    }
    crosswalks = client.get("/api/v1/crosswalks").json()["crosswalks"]
    assert {c["id"]: c["title"] for c in crosswalks}["datacite-to-dc"] == (
        "Discovery export"
    )


@pytest.mark.parametrize(
    ("schemas", "message"),
    [
        ([schema("a", "")], "needs a title"),
        (
            [
                schema("a-1", "A", "a", is_default=True),
                {**schema("a-2", "Other", "a"), "version": "2"},
            ],
            "same title",
        ),
        ([schema("a", "Same"), schema("b", "Same")], "different titles"),
    ],
)
def test_schema_titles_are_checked(tmp_path, schemas, message):
    write_catalog(tmp_path, schemas)
    with pytest.raises(ValueError, match=message):
        Catalog(tmp_path)


@pytest.mark.parametrize(
    ("titles", "message"),
    [((" ",), "needs a title"), (("Same", "Same"), "different titles")],
)
def test_crosswalk_titles_are_checked(tmp_path, titles, message):
    crosswalks = [
        {"id": f"a-to-b-{i}", "title": t, "source_schema": "a", "target_schema": "b"}
        for i, t in enumerate(titles)
    ]
    write_catalog(tmp_path, [schema("a", "A"), schema("b", "B")], crosswalks)
    with pytest.raises(ValueError, match=message):
        Catalog(tmp_path)


def test_each_pair_has_one_default_crosswalk(service):
    catalog = service.catalog
    for c in catalog.crosswalks:
        pair = catalog.crosswalks_between(c.source_schema, c.target_schema)
        assert sum(x.is_default for x in pair) == 1
    # The demo copy shares its pair with the original, which is the default.
    demo = next(c for c in catalog.crosswalks if c.id == "datacite-to-dc-demo")
    assert not demo.is_default


@pytest.mark.parametrize(
    ("defaults", "ok"),
    [((None, None), False), ((True, True), False), ((True, None), True)],
)
def test_several_crosswalks_need_one_default(tmp_path, defaults, ok):
    crosswalks = []
    for i, default in enumerate(defaults):
        c = {"id": f"a-to-b-{i}", "title": f"T{i}", "source_schema": "a"}
        c["target_schema"] = "b"
        if default is not None:
            c["is_default"] = default
        crosswalks.append(c)
    write_catalog(tmp_path, [schema("a", "A"), schema("b", "B")], crosswalks)
    if ok:
        assert [c.is_default for c in Catalog(tmp_path).crosswalks] == [True, False]
    else:
        with pytest.raises(ValueError, match="exactly one default crosswalk"):
            Catalog(tmp_path)
