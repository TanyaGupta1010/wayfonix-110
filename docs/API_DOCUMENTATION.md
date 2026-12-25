# API Documentation

Base URL (local development): `http://127.0.0.1:8000`

Interactive OpenAPI documentation:
- Swagger UI: `/docs`
- ReDoc: `/redoc`
- OpenAPI Schema: `/openapi.json`

All application errors use the standardized `ErrorResponse` shape:

```json
{
  "error": "ERROR_CODE",
  "message": "Human-readable description.",
  "details": null
}
```

Validation errors (`422`) populate `details` with a list of `{ "loc": [...], "msg": "...", "type": "..." }` objects.

---

## 1. Health Check

### `GET /health`

- **Purpose:** Confirm that the API server is running and SQLite responds to `SELECT 1`.
- **Headers:** None required.
- **Parameters:** None.
- **Request Body:** None.

#### Success Response (`200 OK`)

```json
{
  "status": "healthy",
  "database": "connected",
  "app": "Product Management API",
  "version": "1.0.0"
}
```

#### Possible Error Responses

- `503 Service Unavailable` — Database health check failed.

```json
{
  "error": "DATABASE_UNAVAILABLE",
  "message": "The database is currently unavailable.",
  "details": null
}
```

---

## 2. Create Product

### `POST /api/v1/products`

- **Purpose:** Validate and persist a new product in SQLite.
- **Required Headers:** `Content-Type: application/json`
- **Parameters:** None.

#### Request Body (`ProductCreate`)

| Field | Type | Required | Rules |
|---|---|---|---|
| `name` | string | Yes | Trimmed, 2–100 chars, non-blank |
| `description` | string \| null | No | Trimmed, max 500 chars; whitespace-only becomes `null` |
| `price` | decimal \| string \| number | Yes | Finite, `> 0`, `<= 9999999999.99`, max 2 decimals, not boolean |
| `quantity` | strict integer | Yes | `0` to `2147483647`, rejects booleans/floats/strings |
| `category` | string | Yes | Trimmed, 2–50 chars, non-blank |
| `sku` | string | Yes | Trimmed, uppercased, 2–64 chars, `^[A-Z0-9]+(?:[-_][A-Z0-9]+)*$`, unique |
| `is_active` | boolean | No | Defaults to `true` |

Read-only fields (`id`, `created_at`, `updated_at`) are rejected (`extra="forbid"`).

```json
{
  "name": "Wireless Mechanical Keyboard",
  "description": "Compact 75% mechanical keyboard with tactile switches and USB-C.",
  "price": "79.99",
  "quantity": 25,
  "category": "Electronics",
  "sku": "elec-kb-001",
  "is_active": true
}
```

#### Success Response (`201 Created`)

```json
{
  "id": 1,
  "name": "Wireless Mechanical Keyboard",
  "description": "Compact 75% mechanical keyboard with tactile switches and USB-C.",
  "price": "79.99",
  "quantity": 25,
  "category": "Electronics",
  "sku": "ELEC-KB-001",
  "is_active": true,
  "created_at": "2026-12-25T16:25:00.123456Z",
  "updated_at": "2026-12-25T16:25:00.123456Z"
}
```

#### Possible Error Responses

- `409 Conflict` — Duplicate SKU (`DUPLICATE_SKU`) or other constraint conflict (`INTEGRITY_CONFLICT`).
- `422 Unprocessable Content` — Invalid JSON, missing fields, invalid values, or extra read-only fields (`VALIDATION_ERROR`).
- `500 Internal Server Error` — Unexpected or database error (`DATABASE_ERROR` / `INTERNAL_SERVER_ERROR`).
- `503 Service Unavailable` — Database unavailable (`DATABASE_UNAVAILABLE`).

```json
{
  "error": "DUPLICATE_SKU",
  "message": "A product with SKU 'ELEC-KB-001' already exists.",
  "details": null
}
```

---

## 3. List Products

### `GET /api/v1/products`

- **Purpose:** Retrieve products ordered by `id` ascending with pagination and optional filtering.
- **Headers:** None required.

#### Query Parameters

| Parameter | Type | Default | Rules | Description |
|---|---|---|---|---|
| `skip` | integer | `0` | `>= 0` | Number of records to skip |
| `limit` | integer | `20` | `1`–`100` | Maximum records returned |
| `category` | string | `null` | length `1`–`50` | Case-insensitive category match |
| `is_active` | boolean | `null` | `true` / `false` | Filter by active status |

#### Success Response (`200 OK`)

Returns an empty `items` array with `total: 0` if no products match.

```json
{
  "items": [
    {
      "id": 1,
      "name": "Wireless Mechanical Keyboard",
      "description": "Compact 75% mechanical keyboard with tactile switches and USB-C.",
      "price": "79.99",
      "quantity": 25,
      "category": "Electronics",
      "sku": "ELEC-KB-001",
      "is_active": true,
      "created_at": "2026-12-25T16:25:00.123456Z",
      "updated_at": "2026-12-25T16:25:00.123456Z"
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 20
}
```

#### Possible Error Responses

- `422 Unprocessable Content` — Invalid query parameters (e.g., `skip=-1`, `limit=101`).
- `500 Internal Server Error` / `503 Service Unavailable`.

---

## 4. Get Product By ID

### `GET /api/v1/products/{product_id}`

- **Purpose:** Retrieve a single product record by its primary key ID.
- **Headers:** None required.

#### Path Parameters

| Parameter | Type | Rules | Description |
|---|---|---|---|
| `product_id` | integer | `1` to `2147483647` | Unique product identifier |

#### Success Response (`200 OK`)

```json
{
  "id": 1,
  "name": "Wireless Mechanical Keyboard",
  "description": "Compact 75% mechanical keyboard with tactile switches and USB-C.",
  "price": "79.99",
  "quantity": 25,
  "category": "Electronics",
  "sku": "ELEC-KB-001",
  "is_active": true,
  "created_at": "2026-12-25T16:25:00.123456Z",
  "updated_at": "2026-12-25T16:25:00.123456Z"
}
```

#### Possible Error Responses

- `404 Not Found` — Product does not exist (`PRODUCT_NOT_FOUND`).
- `422 Unprocessable Content` — Non-integer, zero, or negative `product_id`.

```json
{
  "error": "PRODUCT_NOT_FOUND",
  "message": "Product with ID 99 was not found.",
  "details": null
}
```

---

## 5. Update Product

### `PUT /api/v1/products/{product_id}`

- **Purpose:** Perform a **full replacement** of all editable fields on an existing product inside a database transaction. Automatically updates `updated_at`.
- **Required Headers:** `Content-Type: application/json`

#### Path Parameters

| Parameter | Type | Rules | Description |
|---|---|---|---|
| `product_id` | integer | `1` to `2147483647` | Target product ID |

#### Request Body (`ProductUpdate`)

All editable fields are required **except `description`** (optional; defaults to `null` if omitted). Supplying `is_active` is required because `PUT` represents full replacement of the resource. Read-only fields (`id`, `created_at`, `updated_at`) are rejected.

```json
{
  "name": "Wireless Mechanical Keyboard Pro",
  "description": "Updated 75% mechanical keyboard with hot-swappable switches.",
  "price": "99.99",
  "quantity": 40,
  "category": "Electronics",
  "sku": "ELEC-KB-001",
  "is_active": true
}
```

#### Success Response (`200 OK`)

```json
{
  "id": 1,
  "name": "Wireless Mechanical Keyboard Pro",
  "description": "Updated 75% mechanical keyboard with hot-swappable switches.",
  "price": "99.99",
  "quantity": 40,
  "category": "Electronics",
  "sku": "ELEC-KB-001",
  "is_active": true,
  "created_at": "2026-12-25T16:25:00.123456Z",
  "updated_at": "2026-12-25T16:28:15.456789Z"
}
```

#### Possible Error Responses

- `404 Not Found` — Product does not exist.
- `409 Conflict` — New SKU collides with another product.
- `422 Unprocessable Content` — Missing required fields, invalid values, or invalid ID.
- `500 Internal Server Error` / `503 Service Unavailable`.

---

## 6. Delete Product

### `DELETE /api/v1/products/{product_id}`

- **Purpose:** Permanently delete a product from SQLite inside a transaction.
- **Headers:** None required.

#### Path Parameters

| Parameter | Type | Rules | Description |
|---|---|---|---|
| `product_id` | integer | `1` to `2147483647` | Target product ID |

#### Success Response (`204 No Content`)

Empty response body (`0` bytes).

#### Possible Error Responses

- `404 Not Found` — Product does not exist.
- `422 Unprocessable Content` — Invalid product ID.
- `500 Internal Server Error` / `503 Service Unavailable`.
