"""Turn HTTP requests into core transformation requests."""

from dataclasses import asdict

from fastapi import APIRouter

from mts.api.dependencies import ServiceDep
from mts.api.schemas import TransformBody
from mts.core.models import TransformationRequest

router = APIRouter(prefix="/api/v1", tags=["transform"])


@router.post("/transform")
def transform(body: TransformBody, service: ServiceDep) -> dict:
    """Transform one metadata record sent as JSON text."""
    result = service.transform(TransformationRequest(**body.model_dump()))
    return asdict(result)
