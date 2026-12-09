"""Turn HTTP requests into core transformation requests."""

from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Form

from mts.api.dependencies import ServiceDep
from mts.api.schemas import ErrorResponse, TransformBody, TransformResponse, UploadForm
from mts.core.exceptions import TransformationError
from mts.core.models import TransformationRequest

router = APIRouter(prefix="/api/v1", tags=["transform"])

ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Invalid request"},
    413: {"model": ErrorResponse, "description": "Configured size limit exceeded"},
    422: {
        "model": ErrorResponse,
        "description": "Source validation, transformation or target validation failed",
    },
    500: {"model": ErrorResponse, "description": "Internal service error"},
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
    raw = form.file.file.read(limit + 1)
    if len(raw) > limit:
        raise TransformationError(
            "metadata_too_large", "Metadata exceeds configured limit"
        )
    try:
        metadata = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TransformationError("invalid_request", "Use UTF-8 metadata") from exc
    if not metadata.strip():
        raise TransformationError("invalid_request", "Supply a non-empty metadata file")
    options = form.model_dump(exclude={"file"})
    result = service.transform(TransformationRequest(metadata=metadata, **options))
    return asdict(result)
