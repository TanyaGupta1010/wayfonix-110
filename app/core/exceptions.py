"""Application-specific exception definitions."""

from typing import Any


class AppError(Exception):
    """Base exception for expected domain and application errors."""

    status_code: int = 500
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

    status_code = 404
    error_code = "PRODUCT_NOT_FOUND"

    def __init__(self, product_id: int) -> None:
        super().__init__(f"Product with ID {product_id} was not found.")
        self.product_id = product_id


class DuplicateSKUError(AppError):
    """Raised when attempting to create or update a product with an existing SKU."""

    status_code = 409
    error_code = "DUPLICATE_SKU"

    def __init__(self, sku: str) -> None:
        super().__init__(f"A product with SKU '{sku}' already exists.")
        self.sku = sku
