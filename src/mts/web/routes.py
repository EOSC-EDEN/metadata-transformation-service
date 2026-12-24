"""The web interface: one form at /, the result rendered below it."""

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from pydantic import ValidationError
from starlette.datastructures import UploadFile

from mts.api.dependencies import ServiceDep
from mts.api.errors import DOMAIN_STATUS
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


def pick(value, options, default=None):
    """The value if it's still offered, else the default if offered, else the first."""
    for candidate in (value, default):
        if candidate in options:
            return candidate
    return options[0] if options else ""


def form_choices(service: TransformationService, values: dict) -> dict:
    """What the form offers for the chosen values, taken from the catalog.

    Each choice narrows the next: source → target → crosswalk → input → output.
    A value that is no longer offered falls back to XML or the first option.
    """
    catalog = service.catalog
    schemas = sorted(catalog.schemas)
    source = pick(values.get("source_schema"), schemas)
    target_schemas = catalog.target_schemas(source)
    target = pick(values.get("target_schema"), target_schemas)
    crosswalks = catalog.crosswalks_between(source, target)
    crosswalk = next(
        (c for c in crosswalks if c.id == values.get("crosswalk_id")),
        next((c for c in crosswalks if c.is_default), None),
    )
    # Only a real choice is sent; with one crosswalk MTS picks it by itself.
    crosswalk_id = crosswalk.id if len(crosswalks) > 1 else None
    input_formats = catalog.input_formats(source, target, crosswalk_id)
    input_format = pick(values.get("input_format"), input_formats, "xml")
    output_formats = catalog.output_formats(source, target, input_format, crosswalk_id)
    return {
        "schemas": schemas,
        # Every format of every schema: the ones that don't work are shown disabled.
        "all_formats": sorted(
            {fmt for schema in catalog.schemas.values() for fmt in schema["formats"]}
        ),
        "target_schemas": target_schemas,
        "crosswalks": crosswalks,
        "crosswalk": crosswalk,
        "input_formats": input_formats,
        "output_formats": output_formats,
        "chosen": {
            "source_schema": source,
            "target_schema": target,
            "crosswalk_id": crosswalk_id,
            "input_format": input_format,
            "output_format": pick(values.get("output_format"), output_formats, "xml"),
        },
        "max_metadata_bytes": service.config.max_metadata_bytes,
    }


def page(request: Request, service, status_code: int = 200, **context):
    """The whole page, or only the result for htmx (which swaps it into #result)."""

    name = "result.html" if request.headers.get("HX-Request") else "index.html"
    values = context.pop("values", {})
    return templates.TemplateResponse(
        request,
        name,
        {
            **form_choices(service, values),
            "capabilities": service.capabilities(),
            "labels": STATUS_LABELS,
            "values": values,
            "config": service.config,
            **context,
        },
        status_code=status_code,
    )


@router.get("/")
def index(request: Request, service: ServiceDep):
    return page(request, service)


@router.get("/choices")
def choices(request: Request, service: ServiceDep):
    """The schema, format and crosswalk choices for htmx, after one of them changed."""
    return templates.TemplateResponse(
        request, "choices.html", form_choices(service, dict(request.query_params))
    )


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
    try:
        metadata = await read_record(form, service.config.max_metadata_bytes)
        options = TransformOptions.model_validate(
            {k: values[k] for k in OPTION_FIELDS if values.get(k)}
        )
        result = await run_in_threadpool(
            service.transform,
            TransformationRequest(metadata=metadata, **options.model_dump()),
        )
    except ValidationError as exc:
        details = [
            {"field": ".".join(map(str, e["loc"])), "message": e["msg"]}
            for e in exc.errors()
        ]
        error = {
            "code": "invalid_request",
            "message": "Check the form.",
            "details": details,
        }
        return page(request, service, 400, values=values, error=error)
    except TransformationError as exc:
        error = {"code": exc.code, "message": str(exc), "stage": exc.stage}
        report = {"status": "failed", "steps": exc.steps}
        status = DOMAIN_STATUS.get(exc.code, 400)
        return page(request, service, status, values=values, error=error, report=report)
    extension = options.output_format
    filename = f"{options.source_schema}-to-{options.target_schema}.{extension}"
    return page(
        request,
        service,
        values=values,
        result=result,
        report=result.report,
        filename=filename,
    )


def too_large(request: Request):
    """The size middleware's answer on the web interface: the form with a message."""
    service = request.app.state.service
    limit = service.config.max_request_bytes
    error = {
        "code": "413",
        "message": f"The request exceeds the limit of {limit:,} bytes.",
    }
    return page(request, service, 413, error=error)
