"""FastAPI application factory: construct dependencies and register routes."""

from fastapi import FastAPI

from mts.config import Config
from mts.core.transformation import TransformationService

from .errors import register_error_handlers
from .routes import catalog, health, transform


def create_app(config: Config | None = None, *, formats=None, engines=None) -> FastAPI:
    """Create an independent app and service, also suitable for pytest fixtures."""
    config = config or Config.from_env()
    app = FastAPI(title="Metadata Transformation Service")
    app.state.service = TransformationService(config, formats=formats, engines=engines)
    app.include_router(health.router)
    app.include_router(catalog.router)
    app.include_router(transform.router)
    register_error_handlers(app)
    return app
