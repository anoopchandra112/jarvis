"""Python Execution and Environment Tools for JARVIS."""

from __future__ import annotations

import os
import sys
from typing import Any, Dict, List, Optional
from app.runtime.terminal_manager import get_terminal_manager


def python_execute(code: str, timeout_seconds: int = 30) -> Dict[str, Any]:
    """Execute Python code in an isolated subprocess."""
    mgr = get_terminal_manager()
    py_exec = sys.executable
    # Pass code via python -c
    escaped_code = code.replace('"', '\\"')
    command = f'"{py_exec}" -c "{escaped_code}"'
    res = mgr.execute_sync(command, timeout_seconds=timeout_seconds)
    return {
        "success": (res.get("exit_code") == 0),
        "exit_code": res.get("exit_code"),
        "stdout": res.get("stdout", ""),
        "stderr": res.get("stderr", ""),
    }


def environment_info() -> Dict[str, Any]:
    """Get Python runtime environment details."""
    return {
        "python_version": sys.version,
        "executable": sys.executable,
        "platform": sys.platform,
        "cwd": os.getcwd(),
        "path_entries_count": len(sys.path),
    }


def run_tests(cwd: str, test_runner: str = "pytest", options: str = "-v") -> Dict[str, Any]:
    """Execute test suite in project directory."""
    mgr = get_terminal_manager()
    command = f"{test_runner} {options}"
    res = mgr.execute_sync(command, cwd=cwd, timeout_seconds=180)
    return {
        "cwd": cwd,
        "runner": test_runner,
        "passed": (res.get("exit_code") == 0),
        "exit_code": res.get("exit_code"),
        "stdout": res.get("stdout", ""),
        "stderr": res.get("stderr", ""),
    }


def register_python_tools(registry: Any) -> None:
    """Register python tools with registry."""
    registry.register("python_execute", python_execute, "Execute Python code snippet.", category="python")
    registry.register("environment_info", environment_info, "Get Python environment info.", category="python")
    registry.register("run_tests", run_tests, "Run test suite (pytest/unittest).", category="python")
