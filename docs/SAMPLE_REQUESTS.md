# Sample Requests & Responses

All examples assume the server is running locally at `http://127.0.0.1:8000` (`uvicorn app.main:app --reload`).

> **Windows PowerShell tip:** Use `curl.exe` instead of `curl` (since `curl` is an alias for `Invoke-WebRequest` in PowerShell 5.1), or use `Invoke-RestMethod`.

---

## 1. Health Check (`GET /health`)

### cURL

```bash
curl -i "http://127.0.0.1:8000/health"
```

### Response (`200 OK`)

```json
{
  "status": "healthy",
  "database": "connected",
  "app": "Product Management API",
  "version": "1.0.0"
}
```

---

## 2. Create Product (`POST /api/v1/products`)

### cURL

```bash
curl -i -X POST "http://127.0.0.1:8000/api/v1/products" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Noise-Cancelling Headphones",
    "description": "Over-ear Bluetooth headphones with 30-hour battery life.",
    "price": "149.99",
    "quantity": 18,
    "category": "Audio",
    "sku": "aud-hp-101",
    "is_active": true
  }'
```

### Response (`201 Created`)

```json
{
  "id": 1,
  "name": "Noise-Cancelling Headphones",
  "description": "Over-ear Bluetooth headphones with 30-hour battery life.",
  "price": "149.99",
  "quantity": 18,
  "category": "Audio",
  "sku": "AUD-HP-101",
  "is_active": true,
  "created_at": "2026-12-25T16:30:00.000000Z",
  "updated_at": "2026-12-25T16:30:00.000000Z"
}
```

### Duplicate SKU Error (`409 Conflict`)

Re-sending the same SKU (even in lowercase `"aud-hp-101"`):

```json
{
  "error": "DUPLICATE_SKU",
  "message": "A product with SKU 'AUD-HP-101' already exists.",
  "details": null
}
```

### Validation Error (`422 Unprocessable Content`)

Sending a negative price and blank name:

```bash
curl -i -X POST "http://127.0.0.1:8000/api/v1/products" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "   ",
    "price": "-12.50",
    "quantity": -2,
    "category": "Audio",
    "sku": "AUD-BAD-1"
  }'
```

```json
{
  "error": "VALIDATION_ERROR",
  "message": "Request validation failed.",
  "details": [
    {
      "loc": ["body", "name"],
      "msg": "String should have at least 2 characters",
      "type": "string_too_short"
    },
    {
      "loc": ["body", "price"],
      "msg": "Value error, Price must be greater than 0.",
      "type": "value_error"
    },
    {
      "loc": ["body", "quantity"],
      "msg": "Input should be greater than or equal to 0",
      "type": "greater_than_equal"
    }
  ]
}
```

---

## 3. List Products (`GET /api/v1/products`)

### cURL (with pagination and filters)

```bash
curl -i "http://127.0.0.1:8000/api/v1/products?skip=0&limit=10&category=audio&is_active=true"
```

### Response (`200 OK`)

```json
{
  "items": [
    {
      "id": 1,
      "name": "Noise-Cancelling Headphones",
      "description": "Over-ear Bluetooth headphones with 30-hour battery life.",
      "price": "149.99",
      "quantity": 18,
      "category": "Audio",
      "sku": "AUD-HP-101",
      "is_active": true,
      "created_at": "2026-12-25T16:30:00.000000Z",
      "updated_at": "2026-12-25T16:30:00.000000Z"
    }
  ],
  "total": 1,
  "skip": 0,
  "limit": 10
}
```

---

## 4. Get Product By ID (`GET /api/v1/products/{product_id}`)

### cURL

```bash
curl -i "http://127.0.0.1:8000/api/v1/products/1"
```

### Response (`200 OK`)

```json
{
  "id": 1,
  "name": "Noise-Cancelling Headphones",
  "description": "Over-ear Bluetooth headphones with 30-hour battery life.",
  "price": "149.99",
  "quantity": 18,
  "category": "Audio",
  "sku": "AUD-HP-101",
  "is_active": true,
  "created_at": "2026-12-25T16:30:00.000000Z",
  "updated_at": "2026-12-25T16:30:00.000000Z"
}
```

### Not Found (`404 Not Found`)

```bash
curl -i "http://127.0.0.1:8000/api/v1/products/999"
```

```json
{
  "error": "PRODUCT_NOT_FOUND",
  "message": "Product with ID 999 was not found.",
  "details": null
}
```

---

## 5. Update Product (`PUT /api/v1/products/{product_id}`)

### cURL

```bash
curl -i -X PUT "http://127.0.0.1:8000/api/v1/products/1" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Noise-Cancelling Headphones Gen 2",
    "description": "Upgraded ANC with spatial audio and USB-C fast charging.",
    "price": "179.99",
    "quantity": 12,
    "category": "Audio",
    "sku": "AUD-HP-101",
    "is_active": true
  }'
```

### Response (`200 OK`)

```json
{
  "id": 1,
  "name": "Noise-Cancelling Headphones Gen 2",
  "description": "Upgraded ANC with spatial audio and USB-C fast charging.",
  "price": "179.99",
  "quantity": 12,
  "category": "Audio",
  "sku": "AUD-HP-101",
  "is_active": true,
  "created_at": "2026-12-25T16:30:00.000000Z",
  "updated_at": "2026-12-25T16:34:22.512000Z"
}
```

---

## 6. Delete Product (`DELETE /api/v1/products/{product_id}`)

### cURL

```bash
curl -i -X DELETE "http://127.0.0.1:8000/api/v1/products/1"
```

### Response (`204 No Content`)

```text
HTTP/1.1 204 No Content
(empty body)
```
