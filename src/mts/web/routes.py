"""The web interface: one form at /, the result rendered below it."""

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from mts.api.dependencies import ServiceDep
from mts.api.schemas import TransformOptions
from mts.api.uploads import decode_record
from mts.core.exceptions import TransformationError
from mts.core.models import TransformationRequest
from mts.core.transformation import TransformationService
from mts.web import templates

router = APIRouter(include_in_schema=False)

OPTION_FIELDS = tuple(TransformOptions.model_fields)
STATUS_LABELS = {
    "success": "Succeeded",
    "success_with_warnings": "Succeeded with warnings",
    "failed": "Failed",
}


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
        {**form_choices(service), "labels": STATUS_LABELS, "values": {}, **context},
        status_code=status_code,
    )


@router.get("/")
def index(request: Request, service: ServiceDep):
    return page(request, service)


async def read_record(form, limit: int) -> str:
    """The pasted text or the uploaded file: exactly one of the two."""
    text = form.get("metadata") or ""
    upload = form.get("file")
    has_text = bool(text.strip())
    has_file = isinstance(upload, UploadFile)  # no file chosen arrives as ""
    if has_text == has_file:  # neither or both
        raise TransformationError(
            "invalid_request", "Paste a record or choose a file: one of the two."
        )
    if has_file:
        return decode_record(await upload.read(limit + 1), limit)
    return text


@router.post("/")
async def transform(request: Request, service: ServiceDep):
    form = await request.form()
    values = {k: v for k, v in form.items() if isinstance(v, str)}
    metadata = await read_record(form, service.config.max_metadata_bytes)
    options = TransformOptions.model_validate(
        {k: values[k] for k in OPTION_FIELDS if values.get(k)}
    )
    result = await run_in_threadpool(
        service.transform,
        TransformationRequest(metadata=metadata, **options.model_dump()),
    )
    return page(request, service, values=values, result=result, report=result.report)
