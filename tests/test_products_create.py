"""Tests for product creation (POST /api/v1/products) and DB constraints."""

from decimal import Decimal
from typing import Any

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.models.product import Product


def test_create_product_success(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> None:
    response = client.post("/api/v1/products", json=sample_product_payload)

    assert response.status_code == 201
    data = response.json()
    assert isinstance(data["id"], int) and data["id"] >= 1
    assert data["name"] == "Wireless Mechanical Keyboard"
    assert data["description"] == "Compact 75% mechanical keyboard with tactile switches."
    assert data["price"] == "79.99"
    assert data["quantity"] == 25
    assert data["category"] == "Electronics"
    assert data["sku"] == "ELEC-KB-001"
    assert data["is_active"] is True
    assert data["created_at"] is not None
    assert data["updated_at"] is not None


def test_create_product_defaults_and_whitespace_normalization(
    client: TestClient,
) -> None:
    payload = {
        "name": "  Ergonomic Mouse  ",
        "description": "   ",
        "price": "45.5",
        "quantity": 10,
        "category": "  Peripherals  ",
        "sku": "  peri-ms-002  ",
    }
    response = client.post("/api/v1/products", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Ergonomic Mouse"
    assert data["description"] is None
    assert data["price"] == "45.50"
    assert data["category"] == "Peripherals"
    assert data["sku"] == "PERI-MS-002"
    assert data["is_active"] is True


def test_create_product_persists_across_sessions(
    client: TestClient,
    session_factory: sessionmaker[Session],
    sample_product_payload: dict[str, Any],
) -> None:
    response = client.post("/api/v1/products", json=sample_product_payload)
    assert response.status_code == 201
    created_id = response.json()["id"]

    with session_factory() as fresh_session:
        record = fresh_session.execute(
            select(Product).where(Product.id == created_id)
        ).scalar_one_or_none()
        assert record is not None
        assert record.sku == "ELEC-KB-001"
        assert record.price == Decimal("79.99")
        assert record.created_at.tzinfo is not None
        assert record.updated_at.tzinfo is not None


def test_create_product_duplicate_sku_rejected(
    client: TestClient,
    created_product: dict[str, Any],
    sample_product_payload: dict[str, Any],
) -> None:
    duplicate_payload = {**sample_product_payload, "sku": created_product["sku"].lower()}
    response = client.post("/api/v1/products", json=duplicate_payload)

    assert response.status_code == 409
    body = response.json()
    assert body["error"] == "DUPLICATE_SKU"
    assert "ELEC-KB-001" in body["message"]


@pytest.mark.parametrize("missing_field", ["name", "price", "quantity", "category", "sku"])
def test_create_product_missing_required_field(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    missing_field: str,
) -> None:
    payload = {k: v for k, v in sample_product_payload.items() if k != missing_field}
    response = client.post("/api/v1/products", json=payload)

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("readonly_field,value", [("id", 99), ("created_at", "2026-01-01T00:00:00Z"), ("updated_at", "2026-01-01T00:00:00Z")])
def test_create_product_rejects_readonly_fields(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    readonly_field: str,
    value: Any,
) -> None:
    payload = {**sample_product_payload, readonly_field: value}
    response = client.post("/api/v1/products", json=payload)

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_db_level_unique_sku_constraint(db_session: Session) -> None:
    first = Product(
        name="Item One",
        price=Decimal("10.00"),
        quantity=1,
        category="General",
        sku="UNIQ-001",
    )
    second = Product(
        name="Item Two",
        price=Decimal("20.00"),
        quantity=2,
        category="General",
        sku="UNIQ-001",
    )
    db_session.add(first)
    db_session.commit()

    db_session.add(second)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


@pytest.mark.parametrize(
    "kwargs",
    [
        {"name": "A", "price": Decimal("10.00"), "quantity": 1, "category": "Cat", "sku": "CK-1"},
        {"name": "Valid", "price": Decimal("0.00"), "quantity": 1, "category": "Cat", "sku": "CK-2"},
        {"name": "Valid", "price": Decimal("-1.00"), "quantity": 1, "category": "Cat", "sku": "CK-3"},
        {"name": "Valid", "price": Decimal("5.00"), "quantity": -1, "category": "Cat", "sku": "CK-4"},
    ],
)
def test_db_level_check_constraints(db_session: Session, kwargs: dict[str, Any]) -> None:
    db_session.add(Product(**kwargs))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
