"""Shared pytest fixtures providing an isolated temporary SQLite database."""

from collections.abc import Generator
from pathlib import Path
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import build_engine, build_session_factory, get_db, init_db
from app.main import create_app


@pytest.fixture()
def test_db_path(tmp_path: Path) -> Path:
    """Return an isolated temporary SQLite database path per test."""
    return tmp_path / "test_products.db"


@pytest.fixture()
def test_engine(test_db_path: Path) -> Generator[Engine, None, None]:
    """Create and initialize a dedicated SQLAlchemy engine for a single test."""
    engine = build_engine(f"sqlite:///{test_db_path}")
    init_db(engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def session_factory(test_engine: Engine) -> sessionmaker[Session]:
    """Provide a sessionmaker bound to the test engine."""
    return build_session_factory(test_engine)


@pytest.fixture()
def db_session(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Yield an isolated SQLAlchemy session and close it after the test."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def app(session_factory: sessionmaker[Session]) -> FastAPI:
    """Build a FastAPI application wired to the isolated test database."""
    application = create_app(initialize_db=False)

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    application.dependency_overrides[get_db] = override_get_db
    return application


@pytest.fixture()
def client(app: FastAPI) -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient for HTTP endpoint tests."""
    with TestClient(app, raise_server_exceptions=False) as test_client:
        yield test_client


@pytest.fixture()
def sample_product_payload() -> dict[str, Any]:
    """Return a valid product creation payload."""
    return {
        "name": "Wireless Mechanical Keyboard",
        "description": "Compact 75% mechanical keyboard with tactile switches.",
        "price": "79.99",
        "quantity": 25,
        "category": "Electronics",
        "sku": "elec-kb-001",
        "is_active": True,
    }


@pytest.fixture()
def created_product(
    client: TestClient,
    sample_product_payload: dict[str, Any],
) -> dict[str, Any]:
    """Create and return one persisted product via the API."""
    response = client.post("/api/v1/products", json=sample_product_payload)
    assert response.status_code == 201
    return response.json()
