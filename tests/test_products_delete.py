"""Tests for product deletion endpoint (DELETE /api/v1/products/{product_id})."""

from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def test_delete_product_success_returns_no_body(
    client: TestClient,
    created_product: dict[str, Any],
) -> None:
    product_id = created_product["id"]
    response = client.delete(f"/api/v1/products/{product_id}")

    assert response.status_code == 204
    assert response.content == b""

    follow_up = client.get(f"/api/v1/products/{product_id}")
    assert follow_up.status_code == 404
    assert client.get("/api/v1/products").json()["total"] == 0


def test_delete_product_not_found(client: TestClient) -> None:
    response = client.delete("/api/v1/products/99999")

    assert response.status_code == 404
    assert response.json()["error"] == "PRODUCT_NOT_FOUND"


def test_delete_product_invalid_id(client: TestClient) -> None:
    response = client.delete("/api/v1/products/0")

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_delete_product_rolls_back_on_commit_error(
    client: TestClient,
    created_product: dict[str, Any],
) -> None:
    product_id = created_product["id"]
    with patch.object(Session, "commit", side_effect=SQLAlchemyError("simulated failure")):
        response = client.delete(f"/api/v1/products/{product_id}")

    assert response.status_code == 500
    assert response.json()["error"] == "DATABASE_ERROR"

    still_exists = client.get(f"/api/v1/products/{product_id}")
    assert still_exists.status_code == 200
