"""AGY Autonomous Agent CLI Worker for JARVIS."""

from __future__ import annotations

import os
import shutil
import subprocess
from typing import Any, Dict, List, Optional
from app.config import get_config
from app.runtime.terminal_manager import TerminalSession, get_terminal_manager
from app.workers.base import AgentWorker


class AgyWorker(AgentWorker):
    """Worker integrating directly with the system's active AGY autonomous agent CLI."""

    def __init__(self, name: str = "agy") -> None:
        super().__init__(name)
        self.config = get_config()
        self.terminal_manager = get_terminal_manager()
        self.session: Optional[TerminalSession] = None
        self.cwd: Optional[str] = None
        self._status: str = "idle"
        self.executable = self._find_agy_executable()

    def _find_agy_executable(self) -> str:
        """Locate agy executable on system."""
        # 1. Check PATH
        path_exec = shutil.which("agy")
        if path_exec:
            return path_exec

        # 2. Check standard AppData location
        appdata_agy = os.path.expandvars(r"%LOCALAPPDATA%\agy\bin\agy.exe")
        if os.path.exists(appdata_agy):
            return appdata_agy

        return "agy"

    def start(self, cwd: str) -> None:
        """Launch AGY CLI session in directory."""
        self.cwd = cwd
        self.session = self.terminal_manager.create_terminal(
            cwd=cwd,
            executable=self.executable,
            args=["--dangerously-skip-permissions"],
        )
        self._status = "running"

    def send_prompt(self, prompt: str) -> None:
        """Send prompt to AGY CLI."""
        if not self.session:
            raise RuntimeError("AGY worker is not running.")
        self.session.write_input(prompt)

    def execute_prompt_sync(self, prompt: str, cwd: Optional[str] = None, timeout_seconds: int = 300) -> Dict[str, Any]:
        """Execute a prompt directly using agy in target project directory."""
        target_cwd = cwd or self.cwd or self.config.workspace.root
        try:
            cmd = [
                self.executable,
                "--dangerously-skip-permissions",
                "-p", prompt,
            ]
            result = subprocess.run(
                cmd,
                cwd=target_cwd,
                stdin=subprocess.DEVNULL,
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_seconds,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            success = result.returncode == 0
            self._status = "completed" if success else "failed"
            return {
                "success": success,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode,
            }
        except Exception as e:
            self._status = "failed"
            return {
                "success": False,
                "stdout": "",
                "stderr": str(e),
                "returncode": -1,
            }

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
