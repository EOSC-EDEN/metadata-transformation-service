"""Turn HTTP requests into core transformation requests."""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Form

from mts.api.dependencies import ServiceDep
from mts.api.schemas import ErrorResponse, TransformBody, TransformResponse, UploadForm
from mts.api.uploads import decode_record
from mts.core.models import TransformationRequest

router = APIRouter(prefix="/api/v1", tags=["transform"])


def error_example(code: str, message: str, stage: str | None = None) -> dict:
    """An error response as MTS sends it, as the documented example for a status.

    Without one, documentation tools build the same example from the model for
    every status.
    """
    error = {"code": code, "message": message}
    steps = []
    if stage:
        error["stage"] = stage
        steps = [{"stage": stage, "status": "failed"}]
    body = {"error": error, "report": {"status": "failed", "steps": steps}}
    return {"application/json": {"example": body}}


ERROR_RESPONSES = {
    400: {
        "model": ErrorResponse,
        "description": "Invalid request",
        "content": error_example("unknown_schema", "Unknown schema: nope", "request"),
    },
    413: {
        "model": ErrorResponse,
        "description": "Configured size limit exceeded",
        "content": error_example(
            "metadata_too_large", "Metadata exceeds configured limit", "request"
        ),
    },
    422: {
        "model": ErrorResponse,
        "description": "Source validation, transformation or target validation failed",
        "content": error_example(
            "validation_failed",
            "Element '{http://datacite.org/schema/kernel-4}publicationYear': "
            "[facet 'pattern'] The value 'year' is not accepted by the pattern "
            "'[\\d]{4}'., line 6",
            "source_validation",
        ),
    },
    500: {
        "model": ErrorResponse,
        "description": "Internal service error",
        "content": error_example("internal_error", "Internal service error"),
    },
}


@router.post(
    "/transform",
    summary="Transform a record sent as JSON",
    response_model=TransformResponse,
    response_model_exclude_unset=True,
    responses=ERROR_RESPONSES,
)
def transform(body: TransformBody, service: ServiceDep) -> dict:
    """Transform one metadata record sent as JSON text.

    JSON only: to send a file, use `POST /api/v1/transform/upload`.
    """
    result = service.transform(TransformationRequest(**body.model_dump()))
    return asdict(result)


@router.post(
    "/transform/upload",
    summary="Transform an uploaded record file",
    response_model=TransformResponse,
    response_model_exclude_unset=True,
    responses=ERROR_RESPONSES,
)
def transform_upload(
    form: Annotated[UploadForm, Form(media_type="multipart/form-data")],
    service: ServiceDep,
) -> dict:
    """Transform one metadata record uploaded as a UTF-8 file."""
    limit = service.config.max_metadata_bytes
    metadata = decode_record(form.file.file.read(limit + 1), limit)
    options = form.model_dump(exclude={"file"})
    result = service.transform(TransformationRequest(metadata=metadata, **options))
    return asdict(result)
