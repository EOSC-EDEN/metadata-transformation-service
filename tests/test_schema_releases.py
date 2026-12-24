"""Schema selection and validation across DataCite releases."""

import json

import pytest
from conftest import CROSSWALK_IDS, ROOT

from mts.core.catalog import Catalog


def test_discovery_defaults(client):
    schemas = client.get("/api/v1/schemas").json()["schemas"]
    choices = {
        s["version"]: s["is_default"] for s in schemas if s["family"] == "datacite"
    }
    assert choices == {"4.1": False, "4.7": True}


@pytest.mark.parametrize("defaults", [(False, False), (True, True)])
def test_ambiguous_defaults_fail(tmp_path, defaults):
    schemas = [
        {
            "id": f"s-{i}",
            "title": "S",
            "family": "s",
            "version": str(i),
            "is_default": default,
        }
        for i, default in enumerate(defaults)
    ]
    (tmp_path / "catalog.json").write_text(json.dumps({"schemas": schemas}))
    with pytest.raises(ValueError, match="exactly one default"):
        Catalog(tmp_path)


def test_reverse_release_validation(client):
    metadata = (ROOT / "examples/inputs/dublincore.xml").read_text()

    def submit(version, doc):
        return client.post(
            "/api/v1/transform",
            json={
                "source_schema": "oai-dc",
                "target_schema": f"datacite-{version}",
                "crosswalk_id": CROSSWALK_IDS["oai-dc", f"datacite-{version}"],
                "metadata": doc,
            },
        )

    base = submit("4.1", metadata)
    newer = submit("4.7", metadata)
    assert base.status_code == newer.status_code == 200
    assert base.json()["metadata"] == newer.json()["metadata"]
    assert newer.json()["report"]["target_schema"] == {
        "id": "datacite-4.7",
        "version": "4.7",
        "family": "datacite",
    }
    preprint = metadata.replace(">Dataset<", ">Preprint<")
    assert submit("4.7", preprint).status_code == 200
    assert submit("4.1", preprint).json()["error"]["stage"] == "target_validation"
    assert (
        submit("4.7", metadata.replace("10.1234/mts-example", "10.bad")).status_code
        == 422
    )
