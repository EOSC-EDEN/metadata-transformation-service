"""The web interface: one form at /, the result rendered below it."""

from fastapi import APIRouter, Request

from mts.api.dependencies import ServiceDep
from mts.core.transformation import TransformationService
from mts.web import templates

router = APIRouter(include_in_schema=False)


def form_choices(service: TransformationService) -> dict:
    """What the form offers, taken from the catalog."""
    schemas = service.catalog.schemas
    return {
        "schemas": sorted(schemas),
        "formats": sorted({fmt for s in schemas.values() for fmt in s["formats"]}),
        "crosswalks": service.catalog.crosswalks,
        "max_metadata_bytes": service.config.max_metadata_bytes,
    }


def page(request: Request, service, status_code: int = 200, **context):
    return templates.TemplateResponse(
        request,
        "index.html",
        {**form_choices(service), "values": {}, **context},
        status_code=status_code,
    )


@router.get("/")
def index(request: Request, service: ServiceDep):
    return page(request, service)
