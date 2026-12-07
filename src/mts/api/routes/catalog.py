"""Publish the capabilities of this particular deployment."""

from dataclasses import asdict

from fastapi import APIRouter

from mts.api.dependencies import ServiceDep

router = APIRouter(prefix="/api/v1", tags=["catalog"])


@router.get("/schemas")
def schemas(service: ServiceDep) -> dict:
    return {
        "schemas": [
            {
                **service.catalog.schema_identity(s["id"]),
                "is_default": s["is_default"],
                "formats": list(s["formats"]),
            }
            for s in service.catalog.schemas.values()
        ]
    }


@router.get("/crosswalks")
def crosswalks(service: ServiceDep) -> dict:
    items = []
    for crosswalk in service.catalog.crosswalks:
        item = asdict(crosswalk)
        del item["path"]
        item.update(service.catalog.supported_formats(crosswalk))
        items.append(item)
    return {"crosswalks": items}


@router.get("/converters")
def converters(service: ServiceDep) -> dict:
    """List direct serialization conversions independently of crosswalks."""
    return {
        "converters": [
            {k: v for k, v in asdict(c).items() if k != "path"}
            for c in service.catalog.converters
        ]
    }


@router.get("/capabilities")
def capabilities(service: ServiceDep) -> dict:
    return {
        "max_metadata_bytes": service.config.max_metadata_bytes,
        "max_request_bytes": service.config.max_request_bytes,
        "input_formats": sorted(
            {
                fmt
                for schema in service.catalog.schemas.values()
                for fmt in schema["formats"]
            }
        ),
        "output_formats": sorted(
            {
                fmt
                for schema in service.catalog.schemas.values()
                for fmt in schema["formats"]
            }
        ),
        "media_types": {name: fmt.media_type for name, fmt in service.formats.items()},
    }
