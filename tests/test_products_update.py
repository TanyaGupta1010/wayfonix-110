"""Tests for product update endpoint (PUT /api/v1/products/{product_id})."""

from datetime import datetime
import time
from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def test_update_product_success_and_updates_timestamp(
    client: TestClient,
    created_product: dict[str, Any],
) -> None:
    original_updated_at = datetime.fromisoformat(created_product["updated_at"])
    # Ensure a measurable UTC clock tick across fast local test runs.
    time.sleep(0.02)

    update_payload = {
        "name": "Wireless Mechanical Keyboard Pro",
        "description": "Upgraded hot-swappable edition.",
        "price": "99.95",
        "quantity": 40,
        "category": "Electronics",
        "sku": "elec-kb-001",
        "is_active": False,
    }
    response = client.put(
        f"/api/v1/products/{created_product['id']}",
        json=update_payload,
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["id"] == created_product["id"]
    assert updated["name"] == "Wireless Mechanical Keyboard Pro"
    assert updated["description"] == "Upgraded hot-swappable edition."
    assert updated["price"] == "99.95"
    assert updated["quantity"] == 40
    assert updated["sku"] == "ELEC-KB-001"
    assert updated["is_active"] is False
    assert updated["created_at"] == created_product["created_at"]
    assert datetime.fromisoformat(updated["updated_at"]) > original_updated_at


def test_update_product_not_found(client: TestClient) -> None:
    payload = {
        "name": "Ghost Item",
        "description": None,
        "price": "19.99",
        "quantity": 5,
        "category": "Misc",
        "sku": "GHOST-001",
        "is_active": True,
    }
    response = client.put("/api/v1/products/99999", json=payload)

    assert response.status_code == 404
    assert response.json()["error"] == "PRODUCT_NOT_FOUND"


def test_update_product_duplicate_sku_conflict_preserves_original(
    client: TestClient,
    created_product: dict[str, Any],
) -> None:
    other = client.post(
        "/api/v1/products",
        json={
            "name": "Desk Lamp",
            "price": "34.00",
            "quantity": 10,
            "category": "Lighting",
            "sku": "LAMP-001",
            "is_active": True,
        },
    )
    assert other.status_code == 201
    other_id = other.json()["id"]

    conflict_payload = {
        "name": "Desk Lamp Renamed",
        "description": "Should not save",
        "price": "50.00",
        "quantity": 2,
        "category": "Lighting",
        "sku": created_product["sku"].lower(),
        "is_active": False,
    }
    response = client.put(f"/api/v1/products/{other_id}", json=conflict_payload)

    assert response.status_code == 409
    assert response.json()["error"] == "DUPLICATE_SKU"

    reloaded = client.get(f"/api/v1/products/{other_id}").json()
    assert reloaded["name"] == "Desk Lamp"
    assert reloaded["sku"] == "LAMP-001"
    assert reloaded["price"] == "34.00"
    assert reloaded["is_active"] is True


def test_update_product_invalid_price_and_quantity_preserve_original(
    client: TestClient,
    created_product: dict[str, Any],
) -> None:
    bad_price = {
        "name": "Changed Name",
        "price": "-10.00",
        "quantity": 5,
        "category": "Electronics",
        "sku": created_product["sku"],
        "is_active": True,
    }
    assert client.put(f"/api/v1/products/{created_product['id']}", json=bad_price).status_code == 422

    bad_quantity = {
        "name": "Changed Name",
        "price": "25.00",
        "quantity": -3,
        "category": "Electronics",
        "sku": created_product["sku"],
        "is_active": True,
    }
    assert client.put(f"/api/v1/products/{created_product['id']}", json=bad_quantity).status_code == 422

    reloaded = client.get(f"/api/v1/products/{created_product['id']}").json()
    assert reloaded["name"] == created_product["name"]
    assert reloaded["price"] == created_product["price"]
    assert reloaded["quantity"] == created_product["quantity"]


def test_update_product_missing_required_field_rejected(
    client: TestClient,
    created_product: dict[str, Any],
) -> None:
    # PUT requires full replacement, including is_active.
    incomplete = {
        "name": "Updated Name",
        "price": "89.99",
        "quantity": 10,
        "category": "Electronics",
        "sku": created_product["sku"],
    }
    response = client.put(f"/api/v1/products/{created_product['id']}", json=incomplete)

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_update_product_rolls_back_on_commit_error(
    client: TestClient,
    created_product: dict[str, Any],
) -> None:
    payload = {
        "name": "Should Roll Back",
        "description": "Must never persist",
        "price": "199.99",
        "quantity": 99,
        "category": "Electronics",
        "sku": created_product["sku"],
        "is_active": False,
    }

    with patch.object(Session, "commit", side_effect=SQLAlchemyError("simulated failure")):
        response = client.put(f"/api/v1/products/{created_product['id']}", json=payload)

    assert response.status_code == 500
    assert response.json()["error"] == "DATABASE_ERROR"

    reloaded = client.get(f"/api/v1/products/{created_product['id']}").json()
    assert reloaded["name"] == created_product["name"]
    assert reloaded["price"] == created_product["price"]
    assert reloaded["is_active"] is True
