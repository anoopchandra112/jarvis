"""Persistent Terminal Session Manager for JARVIS."""

from __future__ import annotations

import collections
import os
import queue
import subprocess
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional
from app.config import get_config
from app.runtime.logger import get_logger
from app.runtime.process_manager import get_process_manager


class TerminalSession:
    """Represents a single persistent interactive terminal or worker session."""

    def __init__(
        self,
        terminal_id: str,
        cwd: str,
        executable: str,
        args: List[str],
        buffer_limit: int = 2000,
    ) -> None:
        self.terminal_id = terminal_id
        self.cwd = cwd
        self.executable = executable
        self.args = args
        self.created_at = time.time()
        self.status = "created"
        self.exit_code: Optional[int] = None
        self.buffer_limit = buffer_limit
        self.output_buffer: collections.deque[str] = collections.deque(maxlen=buffer_limit)
        self.process: Optional[subprocess.Popen[str]] = None
        self._reader_thread: Optional[threading.Thread] = None
        self._err_thread: Optional[threading.Thread] = None
        self._is_alive = False
        self._subscribers: List[Callable[[str], None]] = []

    def start(self) -> None:
        """Launch the persistent subprocess."""
        cmd = [self.executable] + self.args
        self.process = subprocess.Popen(
            cmd,
            cwd=self.cwd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            bufsize=1,
            universal_newlines=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        self.status = "running"
        self._is_alive = True
        get_process_manager().track_process(self.process.pid, {
            "terminal_id": self.terminal_id,
            "cwd": self.cwd,
            "executable": self.executable,
        })

        # Background reader for stdout
        self._reader_thread = threading.Thread(target=self._stream_reader, args=(self.process.stdout, "stdout"), daemon=True)
        self._reader_thread.start()

        # Background reader for stderr
        self._err_thread = threading.Thread(target=self._stream_reader, args=(self.process.stderr, "stderr"), daemon=True)
        self._err_thread.start()

    def _stream_reader(self, pipe: Any, stream_name: str) -> None:
        """Continuously read lines from a stream pipe."""
        if not pipe:
            return
        try:
            for line in iter(pipe.readline, ""):
                if not line:
                    break
                self.output_buffer.append(line)
                for cb in self._subscribers:
                    try:
                        cb(line)
                    except Exception:
                        pass
        except Exception:
            pass
        finally:
            pipe.close()

    def subscribe(self, callback: Callable[[str], None]) -> None:
        """Register output callback for streaming."""
        self._subscribers.append(callback)

    def write_input(self, text: str) -> None:
        """Send stdin input to the process."""
        if not self.process or not self.process.stdin:
            raise RuntimeError(f"Terminal {self.terminal_id} is not active.")
        if not text.endswith("\n"):
            text += "\n"
        self.process.stdin.write(text)
        self.process.stdin.flush()

    def get_output(self, tail_lines: Optional[int] = None) -> str:
        """Retrieve recent output from buffer."""
        if tail_lines:
            lines = list(self.output_buffer)[-tail_lines:]
        else:
            lines = list(self.output_buffer)
        return "".join(lines)

    def is_running(self) -> bool:
        """Check if terminal process is active."""
        if not self.process:
            return False
        ret = self.process.poll()
        if ret is not None:
            self.status = "stopped"
            self.exit_code = ret
            self._is_alive = False
            return False
        return True

    def terminate(self) -> None:
        """Terminate the terminal process."""
        if self.process and self._is_alive:
            get_process_manager().kill_process_tree(self.process.pid)
            self.status = "terminated"
            self._is_alive = False


class TerminalManager:
    """Central manager for persistent terminals and synchronous command execution."""

    def __init__(self) -> None:
        self.config = get_config()
        self.logger = get_logger()
        self._sessions: Dict[str, TerminalSession] = {}

    def create_terminal(
        self,
        cwd: Optional[str] = None,
        terminal_id: Optional[str] = None,
        executable: Optional[str] = None,
        args: Optional[List[str]] = None,
    ) -> TerminalSession:
        """Create and start a new persistent terminal session."""
        tid = terminal_id or f"term_{uuid.uuid4().hex[:8]}"
        target_cwd = cwd or self.config.workspace.root

        # Resolve executable
        if not executable:
            if os.name == "nt":
                executable = "powershell.exe"
                args = args if args is not None else self.config.workers.get("integrated_terminal", {}).shell_args if hasattr(self.config.workers.get("integrated_terminal", {}), "shell_args") else ["-NoProfile"]
            else:
                executable = "/bin/bash"
                args = args if args is not None else []

        session = TerminalSession(
            terminal_id=tid,
            cwd=target_cwd,
            executable=executable,
            args=args or [],
            buffer_limit=self.config.terminal.buffer_limit_lines,
        )
        session.start()
        self._sessions[tid] = session
        return session

    def get_session(self, terminal_id: str) -> Optional[TerminalSession]:
        """Retrieve active terminal session by ID."""
        return self._sessions.get(terminal_id)

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List summary of all tracked terminal sessions."""
        res = []
        for tid, sess in list(self._sessions.items()):
            res.append({
                "terminal_id": tid,
                "cwd": sess.cwd,
                "executable": sess.executable,
                "status": "running" if sess.is_running() else sess.status,
                "created_at": sess.created_at,
                "exit_code": sess.exit_code,
            })
        return res

    def terminate_session(self, terminal_id: str) -> bool:
        """Terminate and remove a terminal session."""
        session = self._sessions.pop(terminal_id, None)
        if session:
            session.terminate()
            return True
        return False

    def execute_sync(
        self,
        command: str,
        cwd: Optional[str] = None,
        timeout_seconds: int = 60,
        shell: bool = True,
    ) -> Dict[str, Any]:
        """Execute a command synchronously and capture exit code, stdout, stderr."""
        target_cwd = cwd or self.config.workspace.root
        start_time = time.time()

        try:
            process = subprocess.Popen(
                command,
                cwd=target_cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                shell=shell,
                universal_newlines=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            stdout, stderr = process.communicate(timeout=timeout_seconds)
            duration_ms = int((time.time() - start_time) * 1000)

            return {
                "command": command,
                "cwd": target_cwd,
                "exit_code": process.returncode,
                "stdout": stdout,
                "stderr": stderr,
                "duration_ms": duration_ms,
                "success": (process.returncode == 0),
            }
        except subprocess.TimeoutExpired:
            process.kill()
            return {
                "command": command,
                "cwd": target_cwd,
                "exit_code": -1,
                "stdout": "",
                "stderr": f"Execution timed out after {timeout_seconds} seconds.",
                "duration_ms": int((time.time() - start_time) * 1000),
                "success": False,
            }
        except Exception as e:
            return {
                "command": command,
                "cwd": target_cwd,
                "exit_code": -1,
                "stdout": "",
                "stderr": str(e),
                "duration_ms": int((time.time() - start_time) * 1000),
                "success": False,
            }


_terminal_mgr: Optional[TerminalManager] = None


def get_terminal_manager() -> TerminalManager:
    """Get singleton TerminalManager instance."""
    global _terminal_mgr
    if _terminal_mgr is None:
        _terminal_mgr = TerminalManager()
    return _terminal_mgr
