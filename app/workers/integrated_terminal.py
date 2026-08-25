"""Integrated Terminal Execution Worker for JARVIS."""

from __future__ import annotations

import os
import time
from typing import Any, Dict, Optional
from app.config import get_config
from app.runtime.terminal_manager import TerminalSession, get_terminal_manager
from app.workers.base import AgentWorker


class IntegratedTerminalWorker(AgentWorker):
    """Primary execution worker for JARVIS using persistent subprocess terminal."""

    def __init__(self, name: str = "integrated_terminal") -> None:
        super().__init__(name)
        self.config = get_config()
        self.terminal_manager = get_terminal_manager()
        self.session: Optional[TerminalSession] = None
        self.cwd: Optional[str] = None
        self._status: str = "idle"

    def start(self, cwd: str) -> None:
        """Start worker in directory."""
        self.cwd = cwd
        exec_name = "powershell.exe" if os.name == "nt" else "/bin/bash"
        args = ["-NoProfile", "-ExecutionPolicy", "Bypass"] if os.name == "nt" else []

        self.session = self.terminal_manager.create_terminal(
            cwd=cwd,
            executable=exec_name,
            args=args,
        )
        self._status = "running"

    def send_prompt(self, prompt: str) -> None:
        """Write instruction/prompt to the terminal session."""
        if not self.session:
            raise RuntimeError("Worker has not been started.")
        self.session.write_input(prompt)

    def execute_task(self, command_or_prompt: str, timeout_seconds: int = 120) -> Dict[str, Any]:
        """Execute a task and wait for completion."""
        if not self.cwd:
            self.cwd = self.config.workspace.root

        # Execute synchronously using terminal manager
        res = self.terminal_manager.execute_sync(
            command=command_or_prompt,
            cwd=self.cwd,
            timeout_seconds=timeout_seconds,
        )
        self._status = "completed" if res.get("success") else "failed"
        return res

    def read_output(self) -> str:
        """Read accumulated terminal buffer."""
        if not self.session:
            return ""
        return self.session.get_output()

    def get_status(self) -> str:
        """Get current status."""
        if self.session and not self.session.is_running():
            self._status = "stopped"
        return self._status

    def stop(self) -> None:
        """Terminate active session."""
        if self.session:
            self.session.terminate()
            self._status = "stopped"
