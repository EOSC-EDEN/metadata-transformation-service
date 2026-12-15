"""FastAPI application factory: construct dependencies and register routes."""

from importlib.metadata import version
from importlib.util import find_spec

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from mts.config import Config
from mts.core.transformation import TransformationService

from .errors import http_error, register_error_handlers
from .routes import catalog, health, transform


def web_extra_installed() -> bool:
    """The `web` extra (pyproject.toml) only adds jinja2, which mts.web needs."""
    return find_spec("jinja2") is not None


def create_app(config: Config | None = None, *, formats=None, engines=None) -> FastAPI:
    """Create an independent app and service, also suitable for pytest fixtures."""
    config = config or Config.from_env()
    app = FastAPI(
        title="Metadata Transformation Service",
        version=version("metadata-transformation-service"),
        description=(
            "Transforms metadata records between schemas and serialization formats "
            "by running managed crosswalks and converters. Every response includes "
            "a transformation report."
        ),
        openapi_tags=[
            {"name": "health", "description": "Whether the service is running."},
            {
                "name": "catalog",
                "description": (
                    "The schemas, crosswalks and converters this instance offers, "
                    "and its limits."
                ),
            },
            {
                "name": "transform",
                "description": (
                    "Transform a metadata record, sent as JSON text or as an "
                    "uploaded file."
                ),
            },
        ],
    )
    app.state.service = TransformationService(config, formats=formats, engines=engines)
    app.include_router(health.router)
    app.include_router(catalog.router)
    app.include_router(transform.router)
    web = None
    if web_extra_installed():
        from mts.web import HERE as WEB_DIR
        from mts.web import routes as web

        app.include_router(web.router)
        app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")
    if config.docs_dir:
        # The built MkDocs site; html=True serves index.html and 404.html.
        app.mount(
            "/documentation",
            StaticFiles(directory=config.docs_dir, html=True),
            name="documentation",
        )

    register_error_handlers(app)

    @app.middleware("http")
    async def limit_request_size(request: Request, call_next):
        """Refuse bodies above max_request_bytes before they are read."""
        length = request.headers.get("content-length", "0")
        if not length.isdigit():
            return http_error(400, "Invalid Content-Length header")
        if int(length) > config.max_request_bytes:
            if web and request.url.path == "/":
                return web.too_large(request)
            return http_error(413, "Request exceeds the configured size limit")
        return await call_next(request)

    return app
