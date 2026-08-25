"""Terminal Tools for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.runtime.terminal_manager import get_terminal_manager


def create_terminal(cwd: Optional[str] = None, executable: Optional[str] = None) -> Dict[str, Any]:
    """Create a persistent terminal session."""
    mgr = get_terminal_manager()
    session = mgr.create_terminal(cwd=cwd, executable=executable)
    return {
        "terminal_id": session.terminal_id,
        "cwd": session.cwd,
        "executable": session.executable,
        "status": session.status,
    }


def execute_command(command: str, cwd: Optional[str] = None, timeout_seconds: int = 60) -> Dict[str, Any]:
    """Execute a single shell command synchronously."""
    mgr = get_terminal_manager()
    return mgr.execute_sync(command=command, cwd=cwd, timeout_seconds=timeout_seconds)


def send_input(terminal_id: str, text: str) -> Dict[str, Any]:
    """Send stdin input to a running terminal session."""
    mgr = get_terminal_manager()
    session = mgr.get_session(terminal_id)
    if not session:
        return {"error": f"Terminal session '{terminal_id}' not found.", "success": False}
    try:
        session.write_input(text)
        return {"terminal_id": terminal_id, "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}


def read_output(terminal_id: str, lines: Optional[int] = None) -> Dict[str, Any]:
    """Read recent stdout/stderr output from a terminal session."""
    mgr = get_terminal_manager()
    session = mgr.get_session(terminal_id)
    if not session:
        return {"error": f"Terminal session '{terminal_id}' not found."}
    output = session.get_output(tail_lines=lines)
    return {
        "terminal_id": terminal_id,
        "output": output,
        "is_running": session.is_running(),
        "status": session.status,
    }


def terminate_terminal(terminal_id: str) -> Dict[str, Any]:
    """Terminate an active terminal session."""
    mgr = get_terminal_manager()
    success = mgr.terminate_session(terminal_id)
    return {"terminal_id": terminal_id, "terminated": success}


def list_terminals() -> Dict[str, Any]:
    """List all registered terminal sessions."""
    mgr = get_terminal_manager()
    sessions = mgr.list_sessions()
    return {"terminals": sessions, "count": len(sessions)}


def register_terminal_tools(registry: Any) -> None:
    """Register terminal tools with the registry."""
    registry.register("create_terminal", create_terminal, "Create a persistent terminal session.", category="terminal")
    registry.register("execute_command", execute_command, "Execute a shell command and capture output.", category="terminal")
    registry.register("send_input", send_input, "Send input to a terminal session.", category="terminal")
    registry.register("read_output", read_output, "Read output from a terminal session.", category="terminal")
    registry.register("terminate_terminal", terminate_terminal, "Terminate a terminal session.", category="terminal")
    registry.register("list_terminals", list_terminals, "List all active terminal sessions.", category="terminal")
