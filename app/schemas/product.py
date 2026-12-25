"""Pydantic 2 request and response schemas for product endpoints."""

from datetime import datetime
from decimal import Decimal, InvalidOperation
import re
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    field_serializer,
    field_validator,
)

SKU_PATTERN = re.compile(r"^[A-Z0-9]+(?:[-_][A-Z0-9]+)*$")
MAX_PRICE = Decimal("9999999999.99")
PRICE_QUANTUM = Decimal("0.01")


def normalize_sku(raw_sku: str) -> str:
    """Trim whitespace and convert SKU to uppercase."""
    return raw_sku.strip().upper()


def _validate_and_normalize_price(value: Any) -> Decimal:
    """Validate monetary input and return a quantized positive Decimal."""
    if isinstance(value, bool):
        raise ValueError("Price must be a valid decimal number, not a boolean.")

    if isinstance(value, Decimal):
        dec_value = value
    elif isinstance(value, int):
        dec_value = Decimal(value)
    elif isinstance(value, float):
        # Convert through str() to avoid binary float representation artifacts.
        dec_value = Decimal(str(value))
    elif isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Price cannot be blank.")
        try:
            dec_value = Decimal(cleaned)
        except InvalidOperation as exc:
            raise ValueError("Price must be a valid decimal number.") from exc
    else:
        raise ValueError("Price must be a valid decimal number.")

    if not dec_value.is_finite():
        raise ValueError("Price must be a finite number (NaN and Infinity are not allowed).")

    if dec_value <= Decimal("0"):
        raise ValueError("Price must be greater than 0.")

    if dec_value > MAX_PRICE:
        raise ValueError(f"Price must not exceed {MAX_PRICE}.")

    exponent = dec_value.normalize().as_tuple().exponent
    if isinstance(exponent, int) and exponent < -2:
        raise ValueError("Price must have at most 2 decimal places.")

    return dec_value.quantize(PRICE_QUANTUM)


class ProductBase(BaseModel):
    """Shared editable product fields and validation rules."""

    name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        description="Product display name (2 to 100 characters).",
        examples=["Wireless Mechanical Keyboard"],
    )
    description: str | None = Field(
        default=None,
        max_length=500,
        description="Optional product description (up to 500 characters).",
        examples=["Compact 75% mechanical keyboard with tactile switches and USB-C."],
    )
    price: Decimal = Field(
        ...,
        description="Unit price in decimal format, finite, greater than 0, max 2 decimal places.",
        examples=["79.99"],
    )
    quantity: StrictInt = Field(
        ...,
        ge=0,
        le=2_147_483_647,
        description="Available inventory count (strict non-negative integer).",
        examples=[25],
    )
    category: str = Field(
        ...,
        min_length=2,
        max_length=50,
        description="Product category name (2 to 50 characters).",
        examples=["Electronics"],
    )
    sku: str = Field(
        ...,
        min_length=2,
        max_length=64,
        description="Unique Stock Keeping Unit (normalized to uppercase).",
        examples=["ELEC-KB-001"],
    )

    @field_validator("name", "category", mode="before")
    @classmethod
    def strip_required_text(cls, value: Any) -> Any:
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("description", mode="before")
    @classmethod
    def strip_optional_description(cls, value: Any) -> Any:
        if value is None:
            return None
        if isinstance(value, str):
            stripped = value.strip()
            return stripped if stripped else None
        return value

    @field_validator("sku", mode="before")
    @classmethod
    def validate_sku_before(cls, value: Any) -> Any:
        if isinstance(value, str):
            return normalize_sku(value)
        return value

    @field_validator("sku")
    @classmethod
    def validate_sku_format(cls, value: str) -> str:
        if not SKU_PATTERN.match(value):
            raise ValueError(
                "SKU must contain only letters, numbers, single hyphens, or single underscores "
                "and cannot start or end with a separator."
            )
        return value

    @field_validator("price", mode="before")
    @classmethod
    def validate_price(cls, value: Any) -> Decimal:
        return _validate_and_normalize_price(value)


class ProductCreate(ProductBase):
    """Request schema for creating a new product (POST)."""

    is_active: bool = Field(
        default=True,
        description="Whether the product is active and available.",
        examples=[True],
    )

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "name": "Wireless Mechanical Keyboard",
                "description": "Compact 75% mechanical keyboard with tactile switches and USB-C.",
                "price": "79.99",
                "quantity": 25,
                "category": "Electronics",
                "sku": "elec-kb-001",
                "is_active": True,
            }
        },
    )


class ProductUpdate(ProductBase):
    """Request schema for full replacement of editable product fields (PUT).

    All editable fields must be supplied except ``description`` (optional,
    defaults to ``null`` if omitted). Read-only fields such as ``id``,
    ``created_at``, and ``updated_at`` are forbidden.
    """

    is_active: bool = Field(
        ...,
        description="Whether the product is active and available.",
        examples=[True],
    )

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "name": "Wireless Mechanical Keyboard Pro",
                "description": "Updated 75% mechanical keyboard with hot-swappable switches.",
                "price": "99.99",
                "quantity": 40,
                "category": "Electronics",
                "sku": "ELEC-KB-001",
                "is_active": True,
            }
        },
    )


class ProductResponse(BaseModel):
    """Response schema returned for a single product."""

    id: int
    name: str
    description: str | None
    price: Decimal
    quantity: int
    category: str
    sku: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Wireless Mechanical Keyboard",
                "description": "Compact 75% mechanical keyboard with tactile switches and USB-C.",
                "price": "79.99",
                "quantity": 25,
                "category": "Electronics",
                "sku": "ELEC-KB-001",
                "is_active": True,
                "created_at": "2026-12-25T16:25:00+00:00",
                "updated_at": "2026-12-25T16:25:00+00:00",
            }
        },
    )

    @field_serializer("price")
    def serialize_price(self, value: Decimal) -> str:
        """Serialize price as an exact two-decimal string to preserve precision."""
        return f"{value.quantize(PRICE_QUANTUM)}"


class ProductListResponse(BaseModel):
    """Paginated response schema for listing products."""

    items: list[ProductResponse]
    total: int = Field(..., ge=0, description="Total number of matching products.")
    skip: int = Field(..., ge=0, description="Number of records skipped.")
    limit: int = Field(..., ge=1, description="Maximum number of records returned.")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "items": [
                    {
                        "id": 1,
                        "name": "Wireless Mechanical Keyboard",
                        "description": "Compact 75% mechanical keyboard with tactile switches.",
                        "price": "79.99",
                        "quantity": 25,
                        "category": "Electronics",
                        "sku": "ELEC-KB-001",
                        "is_active": True,
                        "created_at": "2026-12-25T16:25:00+00:00",
                        "updated_at": "2026-12-25T16:25:00+00:00",
                    }
                ],
                "total": 1,
                "skip": 0,
                "limit": 20,
            }
        }
    )


class ErrorResponse(BaseModel):
    """Standardized JSON error response schema."""

    error: str = Field(..., description="Short machine-readable error code.")
    message: str = Field(..., description="Human-readable error description.")
    details: list[dict[str, Any]] | None = Field(
        default=None,
        description="Optional validation error details.",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "error": "PRODUCT_NOT_FOUND",
                "message": "Product with ID 99 was not found.",
                "details": None,
            }
        }
    )


class HealthResponse(BaseModel):
    """Response schema for the application health check endpoint."""

    status: str = Field(..., examples=["healthy"])
    database: str = Field(..., examples=["connected"])
    app: str = Field(..., examples=["Product Management API"])
    version: str = Field(..., examples=["1.0.0"])
