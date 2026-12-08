"""Health check endpoint."""

from fastapi import APIRouter

from mts.api.schemas import Health

router = APIRouter(tags=["health"])


@router.get("/health", summary="Health check", response_model=Health)
def check_health() -> dict[str, str]:
    """The app only starts after catalog and validators load successfully."""
    return {"status": "ok"}
