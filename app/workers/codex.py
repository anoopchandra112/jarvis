"""Codex CLI Worker Integration for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, Optional
from app.config import get_config
from app.runtime.terminal_manager import TerminalSession, get_terminal_manager
from app.workers.base import AgentWorker


class CodexWorker(AgentWorker):
    """Worker integrating with OpenAI Codex / CLI tools."""

    def __init__(self, name: str = "codex") -> None:
        super().__init__(name)
        self.config = get_config()
        self.terminal_manager = get_terminal_manager()
        self.session: Optional[TerminalSession] = None
        self.cwd: Optional[str] = None
        self._status: str = "idle"

    def start(self, cwd: str) -> None:
        """Launch Codex CLI in directory."""
        self.cwd = cwd
        cli_exec = self.config.codex_cli_path
        self.session = self.terminal_manager.create_terminal(
            cwd=cwd,
            executable=cli_exec,
            args=["--auto"],
        )
        self._status = "running"

    def send_prompt(self, prompt: str) -> None:
        """Send prompt to Codex CLI."""
        if not self.session:
            raise RuntimeError("Codex worker is not running.")
        self.session.write_input(prompt)

    def read_output(self) -> str:
        """Read output stream."""
        if not self.session:
            return ""
        return self.session.get_output()

    def get_status(self) -> str:
        """Get status."""
        if self.session and not self.session.is_running():
            self._status = "stopped"
        return self._status

    def stop(self) -> None:
        """Stop session."""
        if self.session:
            self.session.terminate()
            self._status = "stopped"
