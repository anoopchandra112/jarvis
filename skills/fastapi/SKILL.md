---
name: fastapi
purpose: Production-ready FastAPI development with Pydantic v2, dependency injection, and async routing.
when_to_use:
  - fastapi
  - api
  - backend
  - python api
  - endpoints
  - pydantic
tools_required:
  - list_directory
  - read_file
  - write_file
  - edit_file
  - run_tests
constraints:
  - Use Pydantic v2 schemas (`model_config = ConfigDict(...)` and `Field(...)`).
  - Leverage FastAPI `Depends()` for database sessions and authentication.
  - Implement async route handlers `async def` when performing non-blocking IO.
  - Always write or update corresponding pytest tests in `tests/`.
expected_output: Robust API endpoints with schemas, error handling, and passing pytest tests.
---

# FastAPI Development Skill

## Architecture Guidelines
1. Structure into `routers/`, `schemas/`, `models/`, `services/`, and `core/config.py`.
2. Use `HTTPException` with proper status codes (400, 401, 403, 404, 500).
3. Verify changes with `pytest -v`.
