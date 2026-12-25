# Architecture Overview

The Product Management API uses a clean, layered architecture so that HTTP concerns, validation, business logic, data queries, and database lifecycle stay decoupled and easy to test.

## Request Flow

```mermaid
flowchart LR
    Client["HTTP Client / Swagger UI"] --> Router["Routes Layer (app/api/routes/)"]
    Router --> Schemas["Pydantic Schemas (app/schemas/product.py)"]
    Router --> DI["Dependencies (app/api/dependencies.py)"]
    DI --> Service["Service Layer (app/services/product_service.py)"]
    Service --> Repo["Repository Layer (app/repositories/product_repository.py)"]
    Repo --> Model["SQLAlchemy Model (app/models/product.py)"]
    Model --> DB["SQLite Database (app/db/database.py)"]
    Router -. "Exceptions" .-> Handlers["Centralized Handlers (app/core/exceptions.py)"]
```

## Layer Responsibilities

### 1. Entry Point (`app/main.py`)
- Constructs the FastAPI application via `create_app(initialize_db: bool = True)`.
- Initializes logging from `app/core/config.py`.
- Registers lifespan startup hook calling `init_db()` (disabled in tests so isolated temp databases are used).
- Registers centralized exception handlers and mounts `/health` and `/api/v1/products` routers.

### 2. Core Configuration & Exceptions (`app/core/`)
- `config.py`: `Settings` powered by `pydantic-settings` reads `.env` and environment variables (`DATABASE_URL`, `LOG_LEVEL`, `API_V1_PREFIX`, etc.). Cached via `@lru_cache`.
- `exceptions.py`: Defines `AppError`, `ProductNotFoundError`, `DuplicateSKUError`, and `DatabaseUnavailableError`, plus `register_exception_handlers(app)` returning consistent `ErrorResponse` JSON without leaking internals.

### 3. API Layer (`app/api/`)
- `dependencies.py`: Provides reusable FastAPI dependencies: `DBSessionDep`, `PaginationDep` (`skip`, `limit`), `ProductIdPath` (`>= 1`), and `ProductServiceDep`.
- `routes/products.py`: Maps HTTP verbs to service methods, attaches OpenAPI descriptions, examples, and status codes (`200`, `201`, `204`).
- `routes/health.py`: Verifies database reachability with `SELECT 1`.

### 4. Schemas Layer (`app/schemas/product.py`)
- Enforces input rules with Pydantic 2 (`ProductCreate`, `ProductUpdate`) and `extra="forbid"`.
- Normalizes text and SKUs, validates `Decimal` prices safely, enforces strict integer quantities, and serializes output cleanly (`ProductResponse`, `ProductListResponse`, `ErrorResponse`, `HealthResponse`).

### 5. Service Layer (`app/services/product_service.py`)
- Coordinates business rules: SKU normalization, duplicate checks on create and update, and existence checks.
- **Owns transaction boundaries:** calls `commit()`, `refresh()`, and `rollback()` on `IntegrityError` or `SQLAlchemyError`.
- Translates SQLite unique-SKU `IntegrityError` race conditions into `DuplicateSKUError` (`409`).

### 6. Repository Layer (`app/repositories/product_repository.py`)
- Contains all SQLAlchemy `select`, `func.count`, `add`, `flush`, `delete` operations.
- Knows nothing about HTTP status codes, FastAPI, or JSON responses.
- Does **not** commit mid-operation, allowing the service layer to keep updates atomic.

### 7. Database & Models Layer (`app/db/`, `app/models/`)
- `db/base.py`: Defines `Base(DeclarativeBase)`, `utc_now()`, and `UTCDateTime` (ensuring SQLite round-trips preserve `timezone.utc`).
- `db/database.py`: Builds the SQLAlchemy engine (`check_same_thread=False` for SQLite, `PRAGMA foreign_keys=ON`), `SessionLocal`, `init_db()`, `get_db()` generator dependency (rollback on error + always close), and `check_database_health()`.
- `models/product.py`: Maps `products` with `UniqueConstraint`, five `CheckConstraint` rules, single-column indexes (`name`, `category`, `sku`, `is_active`), and composite index `ix_products_category_is_active`.

## Why Both Pydantic and Database Constraints Exist

- **Pydantic** catches bad client input early and returns detailed `422` messages before any SQL runs.
- **SQLite constraints** (`UNIQUE`, `NOT NULL`, `CHECK`) protect data integrity even if records are written directly, concurrently, or outside FastAPI (such as scripts or race conditions).
