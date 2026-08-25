"""Custom Configurable Worker for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.runtime.terminal_manager import TerminalSession, get_terminal_manager
from app.workers.base import AgentWorker


class CustomWorker(AgentWorker):
    """Generic worker for running arbitrary configured commands/processes."""

    def __init__(self, name: str, executable: str, args: Optional[List[str]] = None) -> None:
        super().__init__(name)
        self.executable = executable
        self.args = args or []
        self.terminal_manager = get_terminal_manager()
        self.session: Optional[TerminalSession] = None
        self.cwd: Optional[str] = None
        self._status: str = "idle"

    def start(self, cwd: str) -> None:
        """Start custom process."""
        self.cwd = cwd
        self.session = self.terminal_manager.create_terminal(
            cwd=cwd,
            executable=self.executable,
            args=self.args,
        )
        self._status = "running"

    def send_prompt(self, prompt: str) -> None:
        """Send input to custom process."""
        if not self.session:
            raise RuntimeError("Custom worker is not running.")
        self.session.write_input(prompt)

    def read_output(self) -> str:
        """Read output buffer."""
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
