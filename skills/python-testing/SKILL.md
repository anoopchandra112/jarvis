---
name: python-testing
purpose: Test-driven validation using pytest, fixtures, mocking, and coverage analysis.
when_to_use:
  - test
  - pytest
  - unittest
  - coverage
  - verification
tools_required:
  - run_tests
  - read_file
  - write_file
  - edit_file
constraints:
  - Use pytest idioms (fixtures, parametrize, tmp_path).
  - Ensure all assertions have informative failure messages when relevant.
  - Run `pytest -v` to ensure 100% test pass rate before marking task done.
expected_output: Comprehensive test files in tests/ and passing test runner results.
---

# Python Testing Skill

## Guidelines
1. Place unit tests under `tests/` mirroring the application package structure.
2. Use `pytest.fixture` for reusable setup/teardown.
3. Verify test execution with `pytest -q`.
