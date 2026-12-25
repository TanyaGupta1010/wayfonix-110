"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import health, products
from app.core.config import configure_logging, get_settings
from app.core.exceptions import register_exception_handlers
from app.db.database import init_db


def create_app(*, initialize_db: bool = True) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if initialize_db:
            init_db()
        yield

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "A RESTful API for managing product records with FastAPI, "
            "SQLAlchemy 2.x, Pydantic 2.x, and SQLite."
        ),
        debug=settings.debug,
        lifespan=lifespan,
    )

    register_exception_handlers(application)
    application.include_router(health.router)
    application.include_router(products.router, prefix=settings.api_v1_prefix)
    return application


app = create_app()
