"""Tests for the health check endpoint and OpenAPI documentation routes."""

from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError


def test_health_check_healthy(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    assert body["app"] == "Product Management API"
    assert "version" in body


def test_health_check_database_unavailable(client: TestClient) -> None:
    exc = OperationalError("SELECT 1", {}, Exception("unable to open database file"))
    with patch("app.api.routes.health.check_database_health", side_effect=exc):
        response = client.get("/health")

    assert response.status_code == 503
    body = response.json()
    assert body["error"] == "DATABASE_UNAVAILABLE"
    assert "unable to open" not in body["message"]


def test_swagger_redoc_and_openapi_accessible(client: TestClient) -> None:
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200

    schema_res = client.get("/openapi.json")
    assert schema_res.status_code == 200
    paths = schema_res.json()["paths"]
    assert "/health" in paths
    assert "/api/v1/products" in paths
    assert "/api/v1/products/{product_id}" in paths
