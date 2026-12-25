"""Business logic service layer for product management."""

import logging

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.exceptions import DuplicateSKUError, ProductNotFoundError
from app.models.product import Product
from app.repositories.product_repository import ProductRepository
from app.schemas.product import ProductCreate, ProductUpdate, normalize_sku

logger = logging.getLogger(__name__)


def _is_unique_sku_violation(exc: IntegrityError) -> bool:
    """Detect whether a SQLAlchemy IntegrityError stems from the unique SKU constraint."""
    message = str(exc.orig).lower() if exc.orig is not None else str(exc).lower()
    return "unique" in message and "sku" in message


class ProductService:
    """Coordinates validation rules, repository calls, and transaction boundaries."""

    def __init__(self, repository: ProductRepository) -> None:
        self.repository = repository

    def create_product(self, payload: ProductCreate) -> Product:
        """Create and persist a new product with duplicate SKU protection."""
        normalized_sku = normalize_sku(payload.sku)
        if self.repository.get_by_sku(normalized_sku) is not None:
            raise DuplicateSKUError(normalized_sku)

        product = Product(
            name=payload.name,
            description=payload.description,
            price=payload.price,
            quantity=payload.quantity,
            category=payload.category,
            sku=normalized_sku,
            is_active=payload.is_active,
        )

        try:
            self.repository.add(product)
            self.repository.db.commit()
            self.repository.db.refresh(product)
            logger.info("Created product id=%s sku=%s", product.id, product.sku)
            return product
        except IntegrityError as exc:
            self.repository.db.rollback()
            if _is_unique_sku_violation(exc):
                raise DuplicateSKUError(normalized_sku) from exc
            raise
        except SQLAlchemyError:
            self.repository.db.rollback()
            raise

    def list_products(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        category: str | None = None,
        is_active: bool | None = None,
    ) -> tuple[list[Product], int]:
        """Retrieve a paginated, optionally filtered list of products."""
        return self.repository.list_products(
            skip=skip,
            limit=limit,
            category=category,
            is_active=is_active,
        )

    def get_product(self, product_id: int) -> Product:
        """Retrieve a single product by ID or raise ProductNotFoundError."""
        product = self.repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(product_id)
        return product

    def update_product(self, product_id: int, payload: ProductUpdate) -> Product:
        """Replace all editable fields of an existing product atomically."""
        product = self.repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(product_id)

        normalized_sku = normalize_sku(payload.sku)
        existing_with_sku = self.repository.get_by_sku(normalized_sku)
        if existing_with_sku is not None and existing_with_sku.id != product_id:
            raise DuplicateSKUError(normalized_sku)

        updates = {
            "name": payload.name,
            "description": payload.description,
            "price": payload.price,
            "quantity": payload.quantity,
            "category": payload.category,
            "sku": normalized_sku,
            "is_active": payload.is_active,
        }

        try:
            self.repository.update(product, updates)
            self.repository.db.commit()
            self.repository.db.refresh(product)
            logger.info("Updated product id=%s sku=%s", product.id, product.sku)
            return product
        except IntegrityError as exc:
            self.repository.db.rollback()
            if _is_unique_sku_violation(exc):
                raise DuplicateSKUError(normalized_sku) from exc
            raise
        except SQLAlchemyError:
            self.repository.db.rollback()
            raise

    def delete_product(self, product_id: int) -> None:
        """Delete an existing product inside a transaction."""
        product = self.repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(product_id)

        try:
            self.repository.delete(product)
            self.repository.db.commit()
            logger.info("Deleted product id=%s sku=%s", product_id, product.sku)
        except SQLAlchemyError:
            self.repository.db.rollback()
            raise
