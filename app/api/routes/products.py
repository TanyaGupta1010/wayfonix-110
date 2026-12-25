"""HTTP route handlers for Product CRUD operations."""

from fastapi import APIRouter, Query, Response, status

from app.api.dependencies import PaginationDep, ProductIdPath, ProductServiceDep
from app.schemas.product import (
    ErrorResponse,
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
)

router = APIRouter(prefix="/products", tags=["Products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product",
    description="Validate and persist a new product record in SQLite. SKUs are normalized to uppercase and must be unique.",
    responses={
        409: {"model": ErrorResponse, "description": "Duplicate SKU conflict."},
        422: {"model": ErrorResponse, "description": "Request validation error."},
        500: {"model": ErrorResponse, "description": "Unexpected internal server error."},
    },
)
def create_product(
    payload: ProductCreate,
    service: ProductServiceDep,
) -> ProductResponse:
    """Create a product and return the persisted record."""
    product = service.create_product(payload)
    return ProductResponse.model_validate(product)


@router.get(
    "",
    response_model=ProductListResponse,
    status_code=status.HTTP_200_OK,
    summary="List products",
    description="Retrieve products with pagination and optional filtering by category and active status.",
    responses={
        422: {"model": ErrorResponse, "description": "Invalid query parameters."},
        500: {"model": ErrorResponse, "description": "Unexpected internal server error."},
    },
)
def list_products(
    pagination: PaginationDep,
    service: ProductServiceDep,
    category: str | None = Query(
        default=None,
        min_length=1,
        max_length=50,
        description="Optional case-insensitive category filter.",
    ),
    is_active: bool | None = Query(
        default=None,
        description="Optional filter for active (true) or inactive (false) products.",
    ),
) -> ProductListResponse:
    """Return paginated product records matching optional filters."""
    items, total = service.list_products(
        skip=pagination.skip,
        limit=pagination.limit,
        category=category,
        is_active=is_active,
    )
    return ProductListResponse(
        items=[ProductResponse.model_validate(item) for item in items],
        total=total,
        skip=pagination.skip,
        limit=pagination.limit,
    )


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="Get product by ID",
    description="Retrieve a single product using its unique positive integer database ID.",
    responses={
        404: {"model": ErrorResponse, "description": "Product not found."},
        422: {"model": ErrorResponse, "description": "Invalid product ID."},
        500: {"model": ErrorResponse, "description": "Unexpected internal server error."},
    },
)
def get_product(
    product_id: ProductIdPath,
    service: ProductServiceDep,
) -> ProductResponse:
    """Return one product by its ID."""
    product = service.get_product(product_id)
    return ProductResponse.model_validate(product)


@router.put(
    "/{product_id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a product",
    description=(
        "Perform a full replacement of all editable product fields. "
        "The ``updated_at`` timestamp is automatically updated."
    ),
    responses={
        404: {"model": ErrorResponse, "description": "Product not found."},
        409: {"model": ErrorResponse, "description": "Duplicate SKU conflict."},
        422: {"model": ErrorResponse, "description": "Request validation error."},
        500: {"model": ErrorResponse, "description": "Unexpected internal server error."},
    },
)
def update_product(
    product_id: ProductIdPath,
    payload: ProductUpdate,
    service: ProductServiceDep,
) -> ProductResponse:
    """Update an existing product atomically."""
    product = service.update_product(product_id, payload)
    return ProductResponse.model_validate(product)


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a product",
    description="Delete an existing product record permanently from SQLite. Returns no response body on success.",
    responses={
        204: {"description": "Product deleted successfully (no content)."},
        404: {"model": ErrorResponse, "description": "Product not found."},
        422: {"model": ErrorResponse, "description": "Invalid product ID."},
        500: {"model": ErrorResponse, "description": "Unexpected internal server error."},
    },
)
def delete_product(
    product_id: ProductIdPath,
    service: ProductServiceDep,
) -> Response:
    """Delete a product and return 204 No Content with an empty body."""
    service.delete_product(product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
