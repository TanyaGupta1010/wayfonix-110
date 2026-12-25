"""Tests for centralized error handling, rollback, and dependency cleanup."""

from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.database import get_db


def test_error_response_structure_is_consistent(client: TestClient) -> None:
    not_found = client.get("/api/v1/products/4040")
    assert not_found.status_code == 404
    assert set(not_found.json().keys()) == {"error", "message", "details"}

    invalid = client.post("/api/v1/products", json={})
    assert invalid.status_code == 422
    assert set(invalid.json().keys()) == {"error", "message", "details"}
    assert isinstance(invalid.json()["details"], list)


def test_integrity_error_returns_safe_409(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> None:
    exc = IntegrityError("INSERT INTO products ...", {}, Exception("CHECK constraint failed"))
    with patch.object(Session, "commit", side_effect=exc):
        response = client.post("/api/v1/products", json=sample_product_payload)

    assert response.status_code == 409
    body = response.json()
    assert body["error"] == "INTEGRITY_CONFLICT"
    assert "INSERT INTO" not in body["message"]


def test_duplicate_sku_race_condition_returns_409(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> None:
    exc = IntegrityError(
        "INSERT INTO products ...",
        {},
        Exception("UNIQUE constraint failed: products.sku"),
    )
    with patch.object(Session, "commit", side_effect=exc):
        response = client.post("/api/v1/products", json=sample_product_payload)

    assert response.status_code == 409
    assert response.json()["error"] == "DUPLICATE_SKU"


def test_operational_error_returns_safe_503(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> None:
    exc = OperationalError("SELECT 1", {}, Exception("database is locked at C:/secret.db"))
    with patch.object(Session, "execute", side_effect=exc):
        response = client.get("/api/v1/products")

    assert response.status_code == 503
    body = response.json()
    assert body["error"] == "DATABASE_UNAVAILABLE"
    assert "secret.db" not in body["message"]


def test_create_rolls_back_on_sqlalchemy_error(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> None:
    with patch.object(Session, "commit", side_effect=SQLAlchemyError("disk I/O error")):
        response = client.post("/api/v1/products", json=sample_product_payload)

    assert response.status_code == 500
    assert response.json()["error"] == "DATABASE_ERROR"
    assert "disk I/O" not in response.json()["message"]
    assert client.get("/api/v1/products").json()["total"] == 0


def test_unexpected_exception_hides_internal_details(app: FastAPI) -> None:
    @app.get("/_test-boom")
    def trigger_boom() -> None:
        raise RuntimeError("sensitive-internal-secret-token")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/_test-boom")

    assert response.status_code == 500
    body = response.json()
    assert body["error"] == "INTERNAL_SERVER_ERROR"
    assert "sensitive-internal-secret-token" not in str(body)
    assert "Traceback" not in str(body)


def test_get_db_rolls_back_and_closes_on_exception() -> None:
    mock_session = MagicMock()
    with patch("app.db.database.SessionLocal", return_value=mock_session):
        gen = get_db()
        yielded = next(gen)
        assert yielded is mock_session
        with pytest.raises(RuntimeError, match="boom"):
            gen.throw(RuntimeError("boom"))

    mock_session.rollback.assert_called_once()
    mock_session.close.assert_called_once()


def test_tests_do_not_touch_project_root_database(test_db_path: Path) -> None:
    project_root_db = Path(__file__).resolve().parent.parent / "products.db"
    assert test_db_path.parent != project_root_db.parent
    assert not project_root_db.exists()
