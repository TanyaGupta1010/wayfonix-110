# Beginner's Guide to This Codebase

This guide explains how **this exact Product Management API** works from first principles. Every example refers to the actual files and functions in this repository.

---

## 1. What FastAPI Does

FastAPI is a Python web framework that turns ordinary Python functions into HTTP API endpoints. In `app/main.py`, `create_app()` creates the `FastAPI` object, registers error handlers, and attaches two routers:

- `health.router` (`GET /health`)
- `products.router` (mounted under `/api/v1`, creating `/api/v1/products`)

FastAPI automatically generates interactive documentation at `/docs` (Swagger UI) and `/redoc` by reading your function signatures, type hints, and Pydantic schemas.

---

## 2. How HTTP Methods Work in This API

| Method | Endpoint | Meaning | Status Code |
|---|---|---|---|
| `POST` | `/api/v1/products` | **Create** a new product | `201 Created` |
| `GET` | `/api/v1/products` | **Read** a list of products | `200 OK` |
| `GET` | `/api/v1/products/{product_id}` | **Read** one product by ID | `200 OK` / `404 Not Found` |
| `PUT` | `/api/v1/products/{product_id}` | **Replace** all editable fields of a product | `200 OK` / `404` / `409` |
| `DELETE` | `/api/v1/products/{product_id}` | **Delete** a product (no body returned) | `204 No Content` / `404` |
| `GET` | `/health` | Check server and database health | `200 OK` / `503` |

---

## 3. Pydantic Schemas vs. SQLAlchemy Models

Beginners often confuse these two because both describe a "product". They have completely different jobs:

| Aspect | Pydantic Schema (`app/schemas/product.py`) | SQLAlchemy Model (`app/models/product.py`) |
|---|---|---|
| **Job** | Validates incoming JSON and formats outgoing JSON | Maps Python objects to rows in the SQLite `products` table |
| **Lives at** | API boundary (HTTP in/out) | Database boundary (SQL in/out) |
| **Examples** | `ProductCreate`, `ProductUpdate`, `ProductResponse` | `Product` |
| **Prevents** | Blank names, `NaN` prices, boolean quantities, extra fields (`id`) | Duplicate SKUs (`UNIQUE`), negative prices (`CHECK`), missing columns (`NOT NULL`) |

**Why both?** Pydantic gives friendly `422` errors before touching the database; SQLite constraints protect your stored data even if two requests arrive at the exact same moment or another script writes directly to SQLite.

---

## 4. How SQLite Stores Information

SQLite is a lightweight database stored in a single file (`products.db`). You don't need a separate database server.

- `build_engine()` in `app/db/database.py` creates the connection engine. It passes `check_same_thread=False` (needed because FastAPI handles requests across threads) and turns on `PRAGMA foreign_keys=ON`.
- `init_db()` calls `Base.metadata.create_all()` on startup to create the `products` table if it does not exist.
- `UTCDateTime` in `app/db/base.py` converts timestamps to UTC on save and re-attaches `timezone.utc` on load, because SQLite itself does not remember timezone offsets.

---

## 5. How Dependency Injection Works in FastAPI

Instead of creating database sessions manually inside every endpoint, FastAPI injects them for you using `Depends(...)`.

Look at `app/api/dependencies.py`:
1. `get_db()` opens a SQLAlchemy `Session`, yields it to the request, rolls back on error, and **always** closes it in `finally`.
2. `get_product_service(db: DBSessionDep)` receives that session, builds `ProductRepository(db)`, and returns `ProductService(repository)`.
3. Route functions simply declare `service: ProductServiceDep` and receive a ready-to-use service.

During testing (`tests/conftest.py`), we use `app.dependency_overrides[get_db] = override_get_db` to swap in a temporary test database **without changing a single line of application code**.

---

## 6. Journey of One Request (`POST /api/v1/products`)

1. **Client sends JSON** to `POST /api/v1/products`.
2. **FastAPI + Pydantic** parse the body into `ProductCreate`:
   - Trims spaces in `name`, `category`, `description`, `sku`.
   - Uppercases `sku` (`"elec-kb-001"` → `"ELEC-KB-001"`).
   - Validates `price` as a finite positive `Decimal` (`Decimal("79.99")`).
   - Checks `quantity` is a strict non-negative `int` (rejects `true`, `1.5`, `-1`).
   - Rejects read-only fields (`id`, `created_at`, `updated_at`).
   - If anything is invalid, `RequestValidationError` triggers immediately and returns `422`.
3. **Route (`create_product` in `app/api/routes/products.py`)** calls `service.create_product(payload)`.
4. **Service (`ProductService.create_product` in `app/services/product_service.py`)**:
   - Checks `self.repository.get_by_sku(normalized_sku)`. If found, raises `DuplicateSKUError`.
   - Builds the `Product` ORM model object.
   - Calls `self.repository.add(product)` (runs `db.add` + `db.flush` inside the open transaction).
   - Calls `db.commit()` and `db.refresh(product)` so SQLite generates `id`, `created_at`, and `updated_at`.
   - If an `IntegrityError` or `SQLAlchemyError` happens, calls `db.rollback()` so nothing is partially saved.
5. **Route** converts the ORM object with `ProductResponse.model_validate(product)`. Pydantic serializes `price` as `"79.99"` and returns HTTP `201 Created`.

---

## 7. How Exceptions Become HTTP Responses

In `app/core/exceptions.py`, `register_exception_handlers(app)` listens for errors globally:

- `ProductNotFoundError` → `404` `{ "error": "PRODUCT_NOT_FOUND", ... }`
- `DuplicateSKUError` → `409` `{ "error": "DUPLICATE_SKU", ... }`
- `RequestValidationError` → `422` `{ "error": "VALIDATION_ERROR", "details": [...] }`
- `IntegrityError` → `409` `{ "error": "INTEGRITY_CONFLICT", ... }`
- `OperationalError` → `503` `{ "error": "DATABASE_UNAVAILABLE", ... }`
- `SQLAlchemyError` → `500` `{ "error": "DATABASE_ERROR", ... }`
- Any other `Exception` → `500` `{ "error": "INTERNAL_SERVER_ERROR", ... }`

This keeps routes clean (no repetitive `try/except` blocks everywhere) and guarantees clients never see sensitive tracebacks or SQL queries.

---

## 8. Key Functions Explained

| Function | File | Inputs | Output | Why It Exists |
|---|---|---|---|---|
| `create_app` | `app/main.py` | `initialize_db: bool` | `FastAPI` | Builds the app cleanly; lets tests skip creating the root `products.db` |
| `get_db` | `app/db/database.py` | none | yields `Session` | Guarantees rollback on error and session cleanup after every request |
| `check_database_health` | `app/db/database.py` | `db: Session` | `None` (raises on failure) | Runs `SELECT 1` so `/health` reports real DB availability |
| `_validate_and_normalize_price` | `app/schemas/product.py` | `Any` | `Decimal` | Blocks booleans, `NaN`, `Infinity`, negatives, and >2 decimals |
| `normalize_sku` | `app/schemas/product.py` | `str` | `str` | Guarantees consistent trimmed uppercase SKUs everywhere |
| `list_products` | `app/repositories/product_repository.py` | `skip`, `limit`, `category`, `is_active` | `(list[Product], int)` | Keeps filtering, counting, and pagination SQL in one place |
| `update_product` | `app/services/product_service.py` | `product_id`, `ProductUpdate` | `Product` | Checks existence & SKU conflicts, updates atomically with rollback |
| `register_exception_handlers` | `app/core/exceptions.py` | `FastAPI` | `None` | Converts all errors into one safe, predictable JSON format |

---

## 9. How Automated Tests Verify the API

The `tests/` directory uses `pytest` and FastAPI's `TestClient` to send real HTTP requests through the full stack (routes → schemas → service → repository → temporary SQLite file) without starting Uvicorn manually.

- `tests/conftest.py` creates a brand-new temporary SQLite database per test using `tmp_path`, so tests never affect each other or your real database.
- Each test file focuses on one area (`create`, `read`, `update`, `delete`, `validation`, `error_handling`, `health`).
- Run `pytest -v` to see every test case pass, and `pytest --cov=app --cov-report=term-missing` to check which lines are covered.
