"""Application exceptions and centralized FastAPI error handlers."""

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Base exception for expected domain and application errors."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: str | None = None,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        if error_code is not None:
            self.error_code = error_code
        self.details = details


class ProductNotFoundError(AppError):
    """Raised when a requested product record does not exist."""

    status_code = status.HTTP_404_NOT_FOUND
    error_code = "PRODUCT_NOT_FOUND"

    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product with ID {product_id} was not found.")
        self.product_id = product_id


class DuplicateSKUError(AppError):
    """Raised when attempting to create or update a product with an existing SKU."""

    status_code = status.HTTP_409_CONFLICT
    error_code = "DUPLICATE_SKU"

    def __init__(self, sku: str) -> None:
        super().__init__(f"A product with SKU '{sku}' already exists.")
        self.sku = sku


class DatabaseUnavailableError(AppError):
    """Raised when database connectivity cannot be established."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "DATABASE_UNAVAILABLE"

    def __init__(self, message: str = "The database is currently unavailable.") -> None:
        super().__init__(message)


def _error_json_response(
    *,
    status_code: int,
    error_code: str,
    message: str,
    details: list[dict[str, Any]] | None = None,
) -> JSONResponse:
    """Build a consistent JSON response matching ErrorResponse."""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": error_code,
            "message": message,
            "details": details,
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register centralized exception handlers on the FastAPI application."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return _error_json_response(
            status_code=exc.status_code,
            error_code=exc.error_code,
            message=exc.message,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        sanitized_details = [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": str(err.get("msg", "Invalid value.")),
                "type": str(err.get("type", "value_error")),
            }
            for err in exc.errors()
        ]
        return _error_json_response(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            error_code="VALIDATION_ERROR",
            message="Request validation failed.",
            details=sanitized_details,
        )

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(
        request: Request,
        _exc: IntegrityError,
    ) -> JSONResponse:
        logger.warning(
            "Database integrity constraint violation on %s %s",
            request.method,
            request.url.path,
        )
        return _error_json_response(
            status_code=status.HTTP_409_CONFLICT,
            error_code="INTEGRITY_CONFLICT",
            message="The request conflicts with existing data or database constraints.",
        )

    @app.exception_handler(OperationalError)
    async def handle_operational_error(
        request: Request,
        _exc: OperationalError,
    ) -> JSONResponse:
        logger.exception(
            "Database operational error on %s %s",
            request.method,
            request.url.path,
        )
        return _error_json_response(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            error_code="DATABASE_UNAVAILABLE",
            message="The database is temporarily unavailable.",
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(
        request: Request,
        _exc: SQLAlchemyError,
    ) -> JSONResponse:
        logger.exception(
            "Database error on %s %s",
            request.method,
            request.url.path,
        )
        return _error_json_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="DATABASE_ERROR",
            message="A database error occurred while processing the request.",
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request,
        _exc: Exception,
    ) -> JSONResponse:
        logger.exception(
            "Unexpected server error on %s %s",
            request.method,
            request.url.path,
        )
        return _error_json_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="INTERNAL_SERVER_ERROR",
            message="An unexpected internal error occurred.",
        )
