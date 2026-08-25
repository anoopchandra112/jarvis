"""Tests for JARVIS permission manager and safety boundary."""

from app.runtime.permission_manager import get_permission_manager


def test_permission_auto_read() -> None:
    pm = get_permission_manager()
    decision, reason = pm.evaluate("list_directory", {"path": "E:\\web"})
    assert decision == "AUTO"

    decision, reason = pm.evaluate("read_file", {"path": "E:\\web\\main.py"})
    assert decision == "AUTO"


def test_permission_ask_destructive() -> None:
    pm = get_permission_manager()
    decision, reason = pm.evaluate("delete_file", {"path": "E:\\web\\main.py"})
    assert decision == "ASK"

    decision, reason = pm.evaluate("git_commit", {"message": "feat: test"})
    assert decision == "ASK"


def test_permission_deny_forbidden_patterns() -> None:
    pm = get_permission_manager()

    # Format disk pattern
    decision, reason = pm.evaluate("execute_command", {"command": "format c: /fs:NTFS"})
    assert decision == "DENY"

    # Recursive root removal
    decision, reason = pm.evaluate("execute_command", {"command": "rm -rf /"})
    assert decision == "DENY"

    # Drop database
    decision, reason = pm.evaluate("execute_command", {"command": "DROP DATABASE production;"})
    assert decision == "DENY"
