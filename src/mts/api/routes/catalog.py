"""Publish the capabilities of this particular deployment."""

from dataclasses import asdict

from fastapi import APIRouter

from mts.api.dependencies import ServiceDep
from mts.api.schemas import (
    Capabilities,
    ConvertersResponse,
    CrosswalksResponse,
    SchemasResponse,
)

router = APIRouter(prefix="/api/v1", tags=["catalog"])


@router.get(
    "/schemas",
    summary="Supported schemas and their formats",
    response_model=SchemasResponse,
)
def schemas(service: ServiceDep) -> dict:
    return {"schemas": service.catalog.schema_list()}


@router.get(
    "/crosswalks", summary="Available crosswalks", response_model=CrosswalksResponse
)
def crosswalks(service: ServiceDep) -> dict:
    items = []
    for crosswalk in service.catalog.crosswalks:
        item = asdict(crosswalk)
        del item["path"]
        item.update(service.catalog.supported_formats(crosswalk))
        items.append(item)
    return {"crosswalks": items}


@router.get(
    "/converters",
    summary="Direct converters within one schema",
    response_model=ConvertersResponse,
)
def converters(service: ServiceDep) -> dict:
    """List direct serialization conversions independently of crosswalks."""
    return {
        "converters": [
            {k: v for k, v in asdict(c).items() if k != "path"}
            for c in service.catalog.converters
        ]
    }


@router.get(
    "/capabilities",
    summary="Limits, input methods, schemas and formats",
    response_model=Capabilities,
)
def capabilities(service: ServiceDep) -> dict:
    return service.capabilities()
