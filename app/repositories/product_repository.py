"""Data access repository for Product ORM operations."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.models.product import Product


class ProductRepository:
    """Encapsulates all SQLAlchemy database queries for products."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, product: Product) -> Product:
        """Stage a new product record and flush to populate generated fields."""
        self.db.add(product)
        self.db.flush()
        return product

    def get_by_id(self, product_id: int) -> Product | None:
        """Retrieve a single product by primary key ID."""
        stmt = select(Product).where(Product.id == product_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_sku(self, sku: str) -> Product | None:
        """Retrieve a single product by normalized SKU."""
        stmt = select(Product).where(Product.sku == sku)
        return self.db.execute(stmt).scalar_one_or_none()

    def list_products(
        self,
        *,
        skip: int = 0,
        limit: int = 20,
        category: str | None = None,
        is_active: bool | None = None,
    ) -> tuple[list[Product], int]:
        """Return a paginated list of products along with the total matching count."""
        filters = []
        if category is not None:
            cleaned_category = category.strip().lower()
            if cleaned_category:
                filters.append(func.lower(Product.category) == cleaned_category)
        if is_active is not None:
            filters.append(Product.is_active == is_active)

        count_stmt = select(func.count(Product.id))
        items_stmt = select(Product)
        if filters:
            count_stmt = count_stmt.where(*filters)
            items_stmt = items_stmt.where(*filters)

        total = int(self.db.execute(count_stmt).scalar_one())
        items_stmt = items_stmt.order_by(Product.id.asc()).offset(skip).limit(limit)
        items = list(self.db.execute(items_stmt).scalars().all())
        return items, total

    def update(self, product: Product, fields: dict[str, object]) -> Product:
        """Apply field changes to an existing product and refresh updated_at."""
        for field_name, value in fields.items():
            setattr(product, field_name, value)
        product.updated_at = utc_now()
        self.db.flush()
        return product

    def delete(self, product: Product) -> None:
        """Mark an existing product for deletion and flush within the session."""
        self.db.delete(product)
        self.db.flush()
