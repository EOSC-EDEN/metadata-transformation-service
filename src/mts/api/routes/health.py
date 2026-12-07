"""Health check endpoint."""

from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def check_health() -> dict[str, str]:
    """The app only starts after catalog and validators load successfully."""
    return {"status": "ok"}
