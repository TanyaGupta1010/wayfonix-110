"""Tests for Pydantic request validation rules and edge cases."""

from typing import Any

from fastapi.testclient import TestClient
import pytest


@pytest.mark.parametrize("bad_name", ["", "   ", "A", "x" * 101])
def test_invalid_name_rejected(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    bad_name: str,
) -> None:
    payload = {**sample_product_payload, "name": bad_name}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_description_exceeding_max_length_rejected(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> None:
    payload = {**sample_product_payload, "description": "d" * 501}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize("bad_category", ["", "  ", "C", "c" * 51])
def test_invalid_category_rejected(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    bad_category: str,
) -> None:
    payload = {**sample_product_payload, "category": bad_category}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 422


@pytest.mark.parametrize(
    "bad_price",
    [
        0,
        "0",
        "0.00",
        -1,
        "-19.99",
        "NaN",
        "Infinity",
        "-Infinity",
        "inf",
        "",
        "   ",
        "abc",
        True,
        False,
        "12.345",
        "10000000000.00",
    ],
)
def test_invalid_price_rejected(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    bad_price: Any,
) -> None:
    payload = {**sample_product_payload, "price": bad_price}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    "valid_price,expected",
    [(10, "10.00"), (19.5, "19.50"), ("0.01", "0.01"), ("123.45", "123.45")],
)
def test_valid_price_formats_normalized(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    valid_price: Any,
    expected: str,
) -> None:
    payload = {**sample_product_payload, "price": valid_price, "sku": f"PRC-{expected.replace('.', '')}"}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 201
    assert response.json()["price"] == expected


@pytest.mark.parametrize("bad_quantity", [-1, -100, True, False, 1.5, 2.0, "5", "abc"])
def test_invalid_quantity_rejected(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    bad_quantity: Any,
) -> None:
    payload = {**sample_product_payload, "quantity": bad_quantity}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_zero_quantity_allowed(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> None:
    payload = {**sample_product_payload, "quantity": 0}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 201
    assert response.json()["quantity"] == 0


@pytest.mark.parametrize(
    "bad_sku",
    ["", "  ", "A", "-ABC", "ABC-", "AB--CD", "BAD SKU", "SKU!@#"],
)
def test_invalid_sku_rejected(
    client: TestClient,
    sample_product_payload: dict[str, Any],
    bad_sku: str,
) -> None:
    payload = {**sample_product_payload, "sku": bad_sku}
    response = client.post("/api/v1/products", json=payload)
    assert response.status_code == 422


def test_malformed_json_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/v1/products",
        content='{"name": "Broken", ',
        headers={"Content-Type": "application/json"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "VALIDATION_ERROR"
    assert isinstance(body["details"], list)
