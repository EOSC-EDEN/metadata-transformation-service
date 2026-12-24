"""Shared fixtures use explicit paths, independent of the working directory."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from mts.api import create_app
from mts.config import Config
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
