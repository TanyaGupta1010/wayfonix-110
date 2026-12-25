"""FastAPI application entry point."""

from fastapi import FastAPI

from app.core.config import configure_logging, get_settings


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(settings.log_level)

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "A RESTful API for managing product records with FastAPI, "
            "SQLAlchemy 2.x, Pydantic 2.x, and SQLite."
        ),
        debug=settings.debug,
    )
    return application


app = create_app()
