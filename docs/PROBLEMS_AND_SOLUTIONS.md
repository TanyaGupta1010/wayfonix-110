# Problems and Solutions

Practical issues relevant to this implementation, how each was identified, how it was resolved, and which tests cover it.

---

### 1. `uvicorn[standard]` Failed to Build `pyyaml` on 32-bit Windows Python 3.14

- **Problem:** Installing `uvicorn[standard]` failed during `pip install -r requirements.txt` when building `pyyaml` from source.
- **Why it occurs:** `uvicorn[standard]` pulls in `pyyaml` as an optional dependency for YAML log configs. No prebuilt wheel was available for `win32`/`cp314`, and Microsoft C++ Build Tools were not installed.
- **How it was identified:** `pip install` exited with `error: Microsoft Visual C++ 14.0 or greater is required`.
- **Solution:** Changed `uvicorn[standard]` to `uvicorn` in `requirements.txt`, which installs cleanly using prebuilt wheels on Windows without losing ASGI serving or `--reload` functionality.
- **Verification:** Clean install into `.venv` succeeded with exit code `0`.

---

### 2. SQLite Strips Timezone Information from `DateTime` Columns

- **Problem:** Reading `created_at` or `updated_at` back from SQLite returns naive `datetime` objects (`tzinfo=None`), even when `DateTime(timezone=True)` is specified.
- **Why it occurs:** SQLite stores timestamps as text/numeric values without native timezone metadata.
- **How it was identified:** Designing `app/db/base.py` and verifying UTC-aware timestamps in Phase 2 (`fetched.created_at.tzinfo`).
- **Solution:** Implemented the `UTCDateTime(TypeDecorator)` column type in `app/db/base.py` that converts outgoing datetimes to UTC and re-attaches `timezone.utc` on read.
- **Test case:** `test_create_product_persists_across_sessions` in `tests/test_products_create.py` asserts `tzinfo is not None` on both timestamps.

---

### 3. Binary Floating-Point Rounding & Non-Finite Monetary Values

- **Problem:** Using Python `float` for prices introduces rounding artifacts (e.g., `0.1 + 0.2 != 0.3`), and inputs like `"NaN"` or `"Infinity"` can sneak through naive numeric parsing.
- **Why it occurs:** IEEE 754 binary floats cannot exactly represent many base-10 decimals and allow special non-finite values.
- **How it was identified:** Requirement review for monetary safety and schema validation design.
- **Solution:** Used SQLAlchemy `Numeric(12, 2, asdecimal=True)`, Python `Decimal`, `str()` conversion for float inputs, `is_finite()` check, max 2 decimal places check, `quantize(Decimal("0.01"))`, and `@field_serializer` emitting exact 2-decimal strings (`"79.99"`).
- **Test case:** `test_invalid_price_rejected` and `test_valid_price_formats_normalized` in `tests/test_validation.py`.

---

### 4. Booleans Passing as Integer Quantities in Python

- **Problem:** In Python, `isinstance(True, int)` is `True`, so normal Pydantic `int` fields silently coerce `true`/`false` to `1`/`0`.
- **Why it occurs:** Python's `bool` subclasses `int`.
- **How it was identified:** Schema validation requirements explicitly require rejecting booleans for `quantity` (and `price`).
- **Solution:** Used Pydantic `StrictInt` for `quantity` (rejects `bool`, `float`, and `str`) and an explicit `isinstance(value, bool)` guard in `_validate_and_normalize_price()`.
- **Test case:** `test_invalid_quantity_rejected` and `test_invalid_price_rejected` in `tests/test_validation.py`.

---

### 5. Duplicate SKU Values and Concurrent Insert Race Conditions

- **Problem:** Case differences (`"elec-01"` vs `"ELEC-01"`) can bypass naive checks, and two concurrent requests can both pass a Python `get_by_sku()` check before inserting.
- **Why it occurs:** Application-layer pre-checks alone are not atomic across concurrent transactions.
- **How it was identified:** Designing uniqueness enforcement across Pydantic, service, and database layers.
- **Solution:** Normalized SKUs with `strip().upper()` in schema and service layers, added `UniqueConstraint("sku", name="uq_products_sku")` at the DB level, and caught `IntegrityError` in `ProductService.create_product()` / `update_product()` to roll back and raise `DuplicateSKUError` (`409`).
- **Test case:** `test_create_product_duplicate_sku_rejected`, `test_db_level_unique_sku_constraint`, and `test_duplicate_sku_race_condition_returns_409`.

---

### 6. Test Runs Touching the Project Root `products.db`

- **Problem:** During Phase 4 smoke testing, `TestClient(app)` executed FastAPI's `lifespan` hook, which called `init_db()` against the default engine and created `products.db` in the project root.
- **Why it occurs:** `create_app()` unconditionally called `init_db()` inside `lifespan` before `dependency_overrides` could isolate the test DB.
- **How it was identified:** Observed `products.db` created in the workspace after the Phase 4 smoke test.
- **Solution:** Added `initialize_db: bool = True` to `create_app()` in `app/main.py` and configured `tests/conftest.py` to call `create_app(initialize_db=False)` with a dedicated temporary SQLite file via pytest's `tmp_path` fixture.
- **Test case:** `test_tests_do_not_touch_project_root_database` in `tests/test_error_handling.py`.

---

### 7. Partial Writes & Uncleaned Sessions After Database Failures

- **Problem:** If a write fails mid-transaction or an exception escapes a request, uncommitted state or open SQLite sessions can leak or leave inconsistent data.
- **Why it occurs:** Missing `rollback()` / `finally: close()` handling around SQLAlchemy sessions.
- **How it was identified:** Transaction boundary review during service and database design.
- **Solution:** Kept `flush()` in the repository, placed `commit()` / `rollback()` in `ProductService`, and wrapped `get_db()` in `try / except: rollback() / finally: close()`.
- **Test case:** `test_update_product_rolls_back_on_commit_error`, `test_delete_product_rolls_back_on_commit_error`, `test_create_rolls_back_on_sqlalchemy_error`, and `test_get_db_rolls_back_and_closes_on_exception`.

---

### 8. Leaking Internal Tracebacks, SQL, or DB Paths in Errors

- **Problem:** Unhandled SQLAlchemy or runtime exceptions expose stack traces, SQL queries, or local file paths to clients if returned directly.
- **Why it occurs:** Default exception bubbling or returning `str(exc)` in API responses.
- **How it was identified:** Error-handling security review.
- **Solution:** Registered centralized handlers in `app/core/exceptions.py` for `AppError`, `RequestValidationError`, `IntegrityError`, `OperationalError`, `SQLAlchemyError`, and `Exception`, returning safe `ErrorResponse` JSON while logging details server-side.
- **Test case:** `test_integrity_error_returns_safe_409`, `test_operational_error_returns_safe_503`, and `test_unexpected_exception_hides_internal_details` in `tests/test_error_handling.py`.
