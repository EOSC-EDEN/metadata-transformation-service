"""Consistent machine-readable errors, including transport failures."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from mts.core.exceptions import TransformationError

DOMAIN_STATUS = {
    "metadata_too_large": 413,
    "validation_failed": 422,
    "execution_failed": 422,
}


def error_response(
    status: int,
    code: str,
    message: str,
    *,
    stage: str | None = None,
    steps: list[dict] | None = None,
    details: list[dict] | None = None,
) -> JSONResponse:
    """Build the error envelope that every MTS error uses."""
    error = {"code": code, "message": message}
    if stage is not None:
        error["stage"] = stage
    if details is not None:
        error["details"] = details
    return JSONResponse(
        {"error": error, "report": {"status": "failed", "steps": steps or []}},
        status_code=status,
    )


def http_error(status: int, message: str) -> JSONResponse:
    """Transport errors (404, 405, 413) use the status number as their code."""
    return error_response(status, str(status), message)


def field_name(loc: tuple) -> str:
    """('body', 'metadata') -> 'metadata'; ('body', 12) or ('body',) -> 'body'."""
    return ".".join(part for part in loc[1:] if isinstance(part, str)) or "body"


def register_error_handlers(app: FastAPI) -> None:
    """Map domain and transport failures to the MTS error envelope."""

    @app.exception_handler(TransformationError)
    async def domain_error(request: Request, exc: TransformationError) -> JSONResponse:
        status = DOMAIN_STATUS.get(exc.code, 400)
        return error_response(
            status, exc.code, str(exc), stage=exc.stage, steps=exc.steps
        )

    @app.exception_handler(HTTPException)
    async def transport_error(request: Request, exc: HTTPException) -> JSONResponse:
        response = http_error(exc.status_code, exc.detail)
        if exc.headers:  # e.g. Allow on a 405, required by RFC 9110
            response.headers.update(exc.headers)
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_request(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            {"field": field_name(e["loc"]), "message": e["msg"], "type": e["type"]}
            for e in exc.errors()
        ]
        return error_response(
            400,
            "invalid_request",
            "The request does not match the API",
            details=details,
        )

    @app.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        return error_response(500, "internal_error", "Internal service error")
