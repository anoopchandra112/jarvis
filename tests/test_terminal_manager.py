"""Tests for terminal session management and execution."""

import os
from app.runtime.terminal_manager import get_terminal_manager


def test_execute_sync() -> None:
    mgr = get_terminal_manager()
    cmd = "echo Hello JARVIS"
    res = mgr.execute_sync(cmd)

    assert res["success"] is True
    assert res["exit_code"] == 0
    assert "Hello JARVIS" in res["stdout"]


def test_terminal_session_lifecycle() -> None:
    mgr = get_terminal_manager()
    session = mgr.create_terminal()

    assert session.terminal_id is not None
    assert session.is_running() is True

    # Terminate session
    terminated = mgr.terminate_session(session.terminal_id)
    assert terminated is True
