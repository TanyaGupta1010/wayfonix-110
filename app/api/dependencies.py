"""Reusable FastAPI dependencies for routes."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Path, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.repositories.product_repository import ProductRepository
from app.services.product_service import ProductService

DBSessionDep = Annotated[Session, Depends(get_db)]

ProductIdPath = Annotated[
    int,
    Path(
        ...,
        ge=1,
        le=2_147_483_647,
        description="Positive integer identifier of the product.",
        examples=[1],
    ),
]


@dataclass(frozen=True)
class PaginationParams:
    """Validated pagination query parameters."""

    skip: int
    limit: int


def get_pagination_params(
    skip: int = Query(
        default=0,
        ge=0,
        description="Number of product records to skip before starting results.",
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
        description="Maximum number of product records to return (1 to 100).",
    ),
) -> PaginationParams:
    """Validate and bundle pagination parameters."""
    return PaginationParams(skip=skip, limit=limit)


PaginationDep = Annotated[PaginationParams, Depends(get_pagination_params)]


def get_product_service(db: DBSessionDep) -> ProductService:
    """Construct a ProductService wired to the current request's database session."""
    repository = ProductRepository(db)
    return ProductService(repository)


ProductServiceDep = Annotated[ProductService, Depends(get_product_service)]
