"""Health check route verifying application and database readiness."""

import logging

from fastapi import APIRouter, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies import DBSessionDep
from app.core.config import get_settings
from app.db.database import check_database_health
from app.schemas.product import ErrorResponse, HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    status_code=status.HTTP_200_OK,
    summary="Application health check",
    description="Verify that the API is running and can successfully query SQLite.",
    responses={
        200: {"model": HealthResponse, "description": "Application and database are healthy."},
        503: {"model": ErrorResponse, "description": "Database connectivity check failed."},
    },
)
def health_check(db: DBSessionDep) -> HealthResponse | JSONResponse:
    """Return service health status after verifying SQLite connectivity."""
    settings = get_settings()
    try:
        check_database_health(db)
    except SQLAlchemyError:
        logger.exception("Database health check failed.")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "DATABASE_UNAVAILABLE",
                "message": "The database is currently unavailable.",
                "details": None,
            },
        )

    return HealthResponse(
        status="healthy",
        database="connected",
        app=settings.app_name,
        version=settings.app_version,
    )
