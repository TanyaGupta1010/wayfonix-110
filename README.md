# Product Management API

A complete, well-structured RESTful **Product Management API** built with **Python**, **FastAPI**, **SQLAlchemy 2.x**, **Pydantic 2.x**, and **SQLite**.

- **GitHub Repository:** [https://github.com/TanyaGupta1010/wayfonix-110](https://github.com/TanyaGupta1010/wayfonix-110)
- **Target Branch:** `main`
- **Owner:** `TanyaGupta1010`

---

## 1. Project Overview

The Product Management API provides persistent CRUD (Create, Read, Update, Delete) management of product records backed by SQLite. It demonstrates clean backend engineering fundamentals: strict input validation, exact decimal handling for prices, database-level constraints, transaction safety with rollbacks, centralized error handling, interactive OpenAPI documentation, and automated testing with `pytest`.

## 2. Objectives

- Expose RESTful endpoints to create, list, fetch, update, and delete products.
- Validate JSON payloads and query parameters using Pydantic 2.
- Persist data reliably in SQLite using SQLAlchemy 2.x ORM with explicit database constraints.
- Separate HTTP routes, schemas, models, repository queries, service business logic, and database lifecycle.
- Handle invalid inputs, duplicate SKUs, missing records, and database failures safely and consistently.
- Provide comprehensive automated tests, coverage metrics, and beginner-friendly documentation.

## 3. Features

- Full product CRUD under `/api/v1/products`.
- Live database connectivity check at `/health` returning `200 OK` or `503 Service Unavailable`.
- Exact monetary storage and serialization using SQLAlchemy `Numeric(12, 2)` and Python `Decimal`.
- Automatic SKU whitespace trimming, uppercase normalization, format validation, and DB-level uniqueness.
- UTC-aware `created_at` and `updated_at` timestamps preserved across SQLite round-trips via `UTCDateTime`.
- Pagination (`skip`, `limit`) and optional filtering (`category`, `is_active`) on `GET /api/v1/products`.
- Strict request validation rejecting blank names, non-finite prices (`NaN`/`Infinity`), booleans as integer quantities, malformed JSON, and read-only fields (`id`, `created_at`, `updated_at`).
- Full-replacement `PUT` semantics with atomic transaction handling and rollback on failure.
- Consistent `ErrorResponse` JSON format (`error`, `message`, `details`) hiding tracebacks, SQL, and DB paths.
- Interactive Swagger UI (`/docs`), ReDoc (`/redoc`), and OpenAPI schema (`/openapi.json`).
- Environment-based configuration via `.env` and `pydantic-settings`.
- 101 automated tests passing with 96% code coverage.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Language | Python 3.11+ (tested on Python 3.14.10, win32) |
| Web Framework | FastAPI (`>=0.115.0,<1.0.0`, tested on 0.168.5) |
| ASGI Server | Uvicorn (`>=0.30.0,<1.0.0`, tested on 0.58.0) |
| Database | SQLite (built-in Python `sqlite3` 3.50.4) |
| ORM | SQLAlchemy 2.x (`>=2.0.30,<3.0.0`, tested on 2.1.10) |
| Validation & Config | Pydantic 2.x (`2.14.4`), `pydantic-settings` (`2.16.4`) |
| Testing & Coverage | `pytest` (`8.4.2`), `pytest-cov` (`6.3.0`), `httpx` (`0.29.0`) |
| API Docs | OpenAPI 3 / Swagger UI / ReDoc |

## 5. Folder Structure

```text
wayfonix-010/
├── app/
│   ├── __init__.py
│   ├── main.py                       # App factory, lifespan, router & handler registration
│   ├── api/
│   │   ├── __init__.py
│   │   ├── dependencies.py           # FastAPI DI helpers (DB session, pagination, service)
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── health.py             # GET /health
│   │       └── products.py           # CRUD endpoints under /api/v1/products
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                 # Environment settings & logging setup
│   │   └── exceptions.py             # Custom exceptions & centralized handlers
│   ├── db/
│   │   ├── __init__.py
│   │   ├── base.py                   # DeclarativeBase, utc_now, UTCDateTime
│   │   └── database.py               # Engine, sessionmaker, init_db, get_db, health query
│   ├── models/
│   │   ├── __init__.py
│   │   └── product.py                # SQLAlchemy Product ORM model
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── product.py                # Pydantic request/response/error schemas
│   ├── services/
│   │   ├── __init__.py
│   │   └── product_service.py        # Business rules & transaction boundaries
│   └── repositories/
│       ├── __init__.py
│       └── product_repository.py     # SQLAlchemy query and persistence methods
├── tests/
│   ├── conftest.py                   # Isolated temporary SQLite fixtures
│   ├── test_products_create.py
│   ├── test_products_read.py
│   ├── test_products_update.py
│   ├── test_products_delete.py
│   ├── test_validation.py
│   ├── test_error_handling.py
│   └── test_health.py
├── docs/
│   ├── API_DOCUMENTATION.md
│   ├── SAMPLE_REQUESTS.md
│   ├── ARCHITECTURE.md
│   ├── PROBLEMS_AND_SOLUTIONS.md
│   └── BEGINNER_GUIDE.md
├── .env.example
├── .gitignore
├── pytest.ini
├── requirements.txt
└── README.md
```

## 6. Architecture Overview

Requests flow through strict layers:

1. **Routes** (`app/api/routes/`) define HTTP paths, status codes, query/path validation, and Swagger metadata.
2. **Schemas** (`app/schemas/product.py`) validate incoming JSON and serialize outgoing responses safely.
3. **Service** (`app/services/product_service.py`) applies business rules (SKU normalization, duplicate detection) and manages transaction boundaries (`commit` / `rollback`).
4. **Repository** (`app/repositories/product_repository.py`) isolates SQLAlchemy query construction and session `flush` operations.
5. **Models & Database** (`app/models/product.py`, `app/db/`) map Python classes to SQLite tables with constraints, indexes, and session lifecycle management.
6. **Exception Handlers** (`app/core/exceptions.py`) translate domain, validation, and database exceptions into standardized JSON responses.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for diagrams and details.

## 7. Database Design

Table: `products`

| Column | Type | Constraints / Index | Description |
|---|---|---|---|
| `id` | `INTEGER` | Primary key, auto-increment | Unique product identifier |
| `name` | `VARCHAR(100)` | `NOT NULL`, indexed, `CHECK (length(trim(name)) >= 2)` | Display name |
| `description` | `VARCHAR(500)` | Nullable | Optional description |
| `price` | `NUMERIC(12, 2)` | `NOT NULL`, `CHECK (price > 0)` | Unit price (Decimal) |
| `quantity` | `INTEGER` | `NOT NULL`, `CHECK (quantity >= 0)` | Stock quantity |
| `category` | `VARCHAR(50)` | `NOT NULL`, indexed, `CHECK (length(trim(category)) >= 2)` | Category |
| `sku` | `VARCHAR(64)` | `NOT NULL`, `UNIQUE`, indexed, `CHECK (length(trim(sku)) >= 1)` | Normalized uppercase SKU |
| `is_active` | `BOOLEAN` | `NOT NULL`, default `true`, indexed | Availability flag |
| `created_at` | `DATETIME` | `NOT NULL` (UTC-aware via `UTCDateTime`) | Creation timestamp |
| `updated_at` | `DATETIME` | `NOT NULL` (UTC-aware via `UTCDateTime`) | Last update timestamp |

Additional composite index: `ix_products_category_is_active` on `(category, is_active)`.

## 8. API Endpoints

| Method | Endpoint | Purpose | Success Status |
|---|---|---|---|
| `GET` | `/health` | Check API & SQLite connectivity | `200 OK` (`503` if DB down) |
| `POST` | `/api/v1/products` | Create a new product | `201 Created` |
| `GET` | `/api/v1/products` | List products (paginated, filterable) | `200 OK` |
| `GET` | `/api/v1/products/{product_id}` | Get one product by ID | `200 OK` |
| `PUT` | `/api/v1/products/{product_id}` | Full replacement update of editable fields | `200 OK` |
| `DELETE` | `/api/v1/products/{product_id}` | Permanently delete a product (empty body) | `204 No Content` |

## 9. Prerequisites

- Python 3.11 or newer
- `pip`
- Git

## 10. Installation & Setup

### Clone the repository

```bash
git clone https://github.com/TanyaGupta1010/wayfonix-110.git
cd wayfonix-110
```

### Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Environment configuration (optional)

Copy `.env.example` to `.env` if you want to customize settings:

**Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**

```bash
cp .env.example .env
```

Default settings work out of the box and create `products.db` in the project root on startup.

## 11. Running the Application

Start the development server:

```bash
uvicorn app.main:app --reload
```

Or on Windows PowerShell using the virtual environment explicitly:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Default local base URL: `http://127.0.0.1:8000`

### Interactive Documentation

- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc:** `http://127.0.0.1:8000/redoc`
- **OpenAPI JSON:** `http://127.0.0.1:8000/openapi.json`

## 12. Running Automated Tests

Run all tests verbosely:

```bash
pytest -v
```

Run tests with code coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

Latest verified test run:

- **101 passed, 0 failed, 0 skipped** (9.67s)
- **96% total coverage** across `app/` (`463` statements, `17` missed)
- 1 upstream deprecation warning from `fastapi.testclient` regarding `httpx` / `httpx2`.

Tests use an isolated temporary SQLite database via pytest's `tmp_path` fixture and never touch the development `products.db`.

## 13. Sample API Requests & Responses

### Create a Product (`POST /api/v1/products`)

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/products" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Wireless Mechanical Keyboard",
    "description": "Compact 75% mechanical keyboard with tactile switches.",
    "price": "79.99",
    "quantity": 25,
    "category": "Electronics",
    "sku": "elec-kb-001",
    "is_active": true
  }'
```

Response (`201 Created`):

```json
{
  "id": 1,
  "name": "Wireless Mechanical Keyboard",
  "description": "Compact 75% mechanical keyboard with tactile switches.",
  "price": "79.99",
  "quantity": 25,
  "category": "Electronics",
  "sku": "ELEC-KB-001",
  "is_active": true,
  "created_at": "2026-12-25T16:25:00.123456Z",
  "updated_at": "2026-12-25T16:25:00.123456Z"
}
```

See [docs/SAMPLE_REQUESTS.md](docs/SAMPLE_REQUESTS.md) for examples covering every endpoint.

## 14. Validation Rules

- `name`: required string, trimmed, 2–100 characters, cannot be blank.
- `description`: optional string, trimmed (whitespace-only becomes `null`), max 500 characters.
- `price`: required finite `Decimal`, greater than `0`, max `9999999999.99`, at most 2 decimal places; rejects booleans, `NaN`, `Infinity`, blank strings, and invalid text. Serialized as a fixed 2-decimal string (e.g. `"79.99"`).
- `quantity`: required strict integer (`bool`, `float`, and `str` rejected), `0` to `2147483647`.
- `category`: required string, trimmed, 2–50 characters, cannot be blank.
- `sku`: required string, trimmed and uppercased, 2–64 characters, matching `^[A-Z0-9]+(?:[-_][A-Z0-9]+)*$`, unique.
- `is_active`: boolean (defaults to `true` on `POST`; required on `PUT` for full replacement).
- Read-only fields (`id`, `created_at`, `updated_at`) are rejected on create/update via `extra="forbid"`.

## 15. Error Handling

All application, validation, and database errors return a consistent JSON structure:

```json
{
  "error": "PRODUCT_NOT_FOUND",
  "message": "Product with ID 99 was not found.",
  "details": null
}
```

| Status | Error Code | When Returned |
|---|---|---|
| `404` | `PRODUCT_NOT_FOUND` | Requested product ID does not exist |
| `409` | `DUPLICATE_SKU` | SKU already belongs to another product |
| `409` | `INTEGRITY_CONFLICT` | Other database integrity constraint violation |
| `422` | `VALIDATION_ERROR` | Invalid JSON, body fields, path ID, or query params |
| `500` | `DATABASE_ERROR` | Non-operational SQLAlchemy error |
| `500` | `INTERNAL_SERVER_ERROR` | Unexpected unhandled application exception |
| `503` | `DATABASE_UNAVAILABLE` | Database connectivity or operational failure |

Internal tracebacks, SQL statements, and file paths are logged server-side and never returned to API clients.

## 16. Additional Documentation

- [API Documentation](docs/API_DOCUMENTATION.md)
- [Sample Requests & Responses](docs/SAMPLE_REQUESTS.md)
- [Architecture Overview](docs/ARCHITECTURE.md)
- [Problems & Solutions](docs/PROBLEMS_AND_SOLUTIONS.md)
- [Beginner Explanation Guide](docs/BEGINNER_GUIDE.md)

## 17. Limitations

- SQLite is intended for local development, assignments, and low-concurrency workloads; it is not ideal for heavy concurrent multi-writer production deployments.
- No authentication, authorization, or rate limiting is implemented (outside the scope of this assignment).
- `PUT` implements full replacement only; partial `PATCH` updates are not implemented.
- Database tables are initialized via `Base.metadata.create_all()`; schema migrations (Alembic) are not included.

## 18. Future Improvements

- Add Alembic database migrations for versioned schema changes.
- Add optional `PATCH /api/v1/products/{product_id}` for partial updates.
- Add sorting (`sort_by`, `order`) and keyword search (`q`) query parameters.
- Add authentication/RBAC if deployed in a multi-user environment.
- Migrate to PostgreSQL for high-concurrency production workloads.
