"""Shared fixtures use explicit paths, independent of the working directory."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mts.api import create_app
from mts.config import Config
from mts.core.exceptions import TransformationError
from mts.core.transformation import TransformationService

ROOT = Path(__file__).resolve().parents[1]

# The crosswalk between each pair of shipped schemas; a request has to name it.
CROSSWALK_IDS = {
    ("datacite-4.1", "oai-dc"): "datacite-to-dc",
    ("oai-dc", "datacite-4.1"): "dc-to-datacite",
    ("datacite-4.7", "oai-dc"): "datacite-4.7-to-dc",
    ("oai-dc", "datacite-4.7"): "dc-to-datacite-4.7",
}


@pytest.fixture
def config():
    return Config(resource_path=ROOT / "resources")


@pytest.fixture
def service(config):
    return TransformationService(config)


@pytest.fixture
def client(config):
    return TestClient(create_app(config))


@pytest.fixture
def metadata():
    return (ROOT / "examples/inputs/datacite.xml").read_text()


def verdicts(service, schema, text, fmt):
    """Whether a record is valid as it is, and after conversion to the other format.

    The conversion runs without validating first, so a mistake reaches the other
    format's schema. A conversion that stops counts as invalid.
    """
    other = "xml" if fmt == "json" else "json"
    validators = service.validator.validators
    converter = service.catalog.converter(schema, fmt, other)

    def valid(validate, content):
        try:
            validate(content)
        except ValueError:
            return False
        return True

    try:
        converted, _ = service.operation_engines[converter.id].transform(
            text, converter
        )
    except TransformationError:
        return valid(validators[schema, fmt], text), False
    return valid(validators[schema, fmt], text), valid(
        validators[schema, other], converted
    )
