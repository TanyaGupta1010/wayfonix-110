"""Tests for product retrieval endpoints (GET /api/v1/products)."""

from fastapi.testclient import TestClient
import pytest


def _seed_products(client: TestClient) -> list[dict]:
    samples = [
        {
            "name": "Mechanical Keyboard",
            "price": "79.99",
            "quantity": 15,
            "category": "Electronics",
            "sku": "ELEC-001",
            "is_active": True,
        },
        {
            "name": "USB-C Dock",
            "price": "129.00",
            "quantity": 8,
            "category": "Electronics",
            "sku": "ELEC-002",
            "is_active": False,
        },
        {
            "name": "Standing Desk",
            "price": "399.50",
            "quantity": 4,
            "category": "Furniture",
            "sku": "FURN-001",
            "is_active": True,
        },
        {
            "name": "Notebook Set",
            "price": "14.25",
            "quantity": 50,
            "category": "Stationery",
            "sku": "STAT-001",
            "is_active": True,
        },
    ]
    created = []
    for item in samples:
        res = client.post("/api/v1/products", json=item)
        assert res.status_code == 201
        created.append(res.json())
    return created


def test_list_products_empty(client: TestClient) -> None:
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "skip": 0, "limit": 20}


def test_list_products_all(client: TestClient) -> None:
    seeded = _seed_products(client)
    response = client.get("/api/v1/products")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == len(seeded)
    assert len(body["items"]) == len(seeded)
    assert body["skip"] == 0
    assert body["limit"] == 20


def test_list_products_pagination(client: TestClient) -> None:
    seeded = _seed_products(client)

    page1 = client.get("/api/v1/products?skip=0&limit=2")
    page2 = client.get("/api/v1/products?skip=2&limit=2")
    page3 = client.get("/api/v1/products?skip=10&limit=2")

    assert page1.status_code == 200
    assert [item["id"] for item in page1.json()["items"]] == [seeded[0]["id"], seeded[1]["id"]]
    assert page1.json()["total"] == 4

    assert page2.status_code == 200
    assert [item["id"] for item in page2.json()["items"]] == [seeded[2]["id"], seeded[3]["id"]]

    assert page3.status_code == 200
    assert page3.json()["items"] == []
    assert page3.json()["total"] == 4


def test_list_products_filter_by_category_case_insensitive(client: TestClient) -> None:
    _seed_products(client)
    response = client.get("/api/v1/products?category=electronics")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert {item["sku"] for item in body["items"]} == {"ELEC-001", "ELEC-002"}


def test_list_products_filter_by_active_status(client: TestClient) -> None:
    _seed_products(client)

    active = client.get("/api/v1/products?is_active=true")
    inactive = client.get("/api/v1/products?is_active=false")

    assert active.status_code == 200
    assert active.json()["total"] == 3
    assert all(item["is_active"] is True for item in active.json()["items"])

    assert inactive.status_code == 200
    assert inactive.json()["total"] == 1
    assert inactive.json()["items"][0]["sku"] == "ELEC-002"


def test_list_products_combined_filters(client: TestClient) -> None:
    _seed_products(client)
    response = client.get("/api/v1/products?category=Electronics&is_active=true")

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["sku"] == "ELEC-001"


@pytest.mark.parametrize("query", ["skip=-1", "limit=0", "limit=101", "skip=abc", "limit=xyz"])
def test_list_products_invalid_pagination(client: TestClient, query: str) -> None:
    response = client.get(f"/api/v1/products?{query}")

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"


def test_get_product_by_id_success(
    client: TestClient,
    created_product: dict,
) -> None:
    response = client.get(f"/api/v1/products/{created_product['id']}")

    assert response.status_code == 200
    assert response.json() == created_product


def test_get_product_not_found(client: TestClient) -> None:
    response = client.get("/api/v1/products/99999")

    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "PRODUCT_NOT_FOUND"
    assert "99999" in body["message"]


@pytest.mark.parametrize("bad_id", ["0", "-5", "abc"])
def test_get_product_invalid_id(client: TestClient, bad_id: str) -> None:
    response = client.get(f"/api/v1/products/{bad_id}")

    assert response.status_code == 422
    assert response.json()["error"] == "VALIDATION_ERROR"
