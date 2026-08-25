"""OS Process Management for JARVIS."""

from __future__ import annotations

import os
import signal
import subprocess
from typing import Any, Dict, List, Optional
import psutil


class ProcessManager:
    """Manages background OS processes, monitoring and graceful termination."""

    def __init__(self) -> None:
        self._tracked_pids: Dict[int, Dict[str, Any]] = {}

    def track_process(self, pid: int, metadata: Dict[str, Any]) -> None:
        """Register a PID to track."""
        self._tracked_pids[pid] = metadata

    def unregister_process(self, pid: int) -> None:
        """Stop tracking a PID."""
        self._tracked_pids.pop(pid, None)

    def is_running(self, pid: int) -> bool:
        """Check if process is active."""
        try:
            return psutil.pid_exists(pid) and psutil.Process(pid).is_running()
        except Exception:
            return False

    def kill_process_tree(self, pid: int, timeout_seconds: int = 5) -> bool:
        """Recursively kill a process and all its children."""
        try:
            if not psutil.pid_exists(pid):
                return True
            parent = psutil.Process(pid)
            children = parent.children(recursive=True)
            for child in children:
                try:
                    child.terminate()
                except Exception:
                    pass
            parent.terminate()

            gone, alive = psutil.wait_procs(children + [parent], timeout=timeout_seconds)
            for p in alive:
                try:
                    p.kill()
                except Exception:
                    pass
            self.unregister_process(pid)
            return True
        except Exception:
            return False

    def list_tracked(self) -> List[Dict[str, Any]]:
        """List active tracked processes."""
        results = []
        for pid, meta in list(self._tracked_pids.items()):
            active = self.is_running(pid)
            results.append({
                "pid": pid,
                "is_running": active,
                **meta,
            })
        return results


    def start_server_process(
        self,
        target_dir: str,
        port: int = 5001,
        host: str = "127.0.0.1",
        open_browser_tab: bool = True,
    ) -> Dict[str, Any]:
        """Launch background web server process for a project, verify port listening, and probe health."""
        import sys
        import time
        import urllib.request
        import webbrowser
        from pathlib import Path
        from app.tools.browser import check_port_listening, browser_screenshot

        p_dir = Path(target_dir).resolve()

        # 1. Determine launch command
        py_exec = sys.executable
        cmd = None

        if (p_dir / "backend" / "main.py").exists():
            cmd = [py_exec, "-m", "uvicorn", "backend.main:app", "--host", host, "--port", str(port), "--app-dir", str(p_dir)]
        elif (p_dir / "main.py").exists():
            cmd = [py_exec, "-m", "uvicorn", "main:app", "--host", host, "--port", str(port), "--app-dir", str(p_dir)]
        elif (p_dir / "app.py").exists():
            cmd = [py_exec, "app.py"]
        elif (p_dir / "package.json").exists():
            cmd = ["npm", "start"]
        elif (p_dir / "static" / "index.html").exists() or (p_dir / "index.html").exists():
            cmd = [py_exec, "-m", "http.server", str(port), "--directory", str(p_dir)]
        else:
            cmd = [py_exec, "-m", "http.server", str(port), "--directory", str(p_dir)]

        # 2. Check if port is already occupied
        port_check = check_port_listening(port=port, host=host)
        if port_check.get("is_listening"):
            return {
                "success": True,
                "port": port,
                "url": f"http://localhost:{port}",
                "status": "ONLINE",
                "message": f"Server is already online and listening on port {port}.",
            }

        # 3. Launch background subprocess
        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(p_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
            )
            self.track_process(proc.pid, {
                "command": " ".join(cmd),
                "cwd": str(p_dir),
                "port": port,
                "type": "web_server",
            })

            # 4. Poll port for up to 6 seconds
            online = False
            for _ in range(12):
                time.sleep(0.5)
                if check_port_listening(port=port, host=host).get("is_listening"):
                    online = True
                    break
                if proc.poll() is not None:
                    # Process died
                    _, err = proc.communicate(timeout=2)
                    return {
                        "success": False,
                        "port": port,
                        "status": "CRASHED",
                        "error": err.decode("utf-8", errors="replace"),
                        "message": f"Server process exited unexpectedly with code {proc.returncode}.",
                    }

            if not online:
                return {
                    "success": False,
                    "port": port,
                    "status": "TIMEOUT",
                    "message": f"Server process started (PID {proc.pid}) but port {port} did not become active within timeout.",
                }

            # 5. Take screenshot via Playwright & open browser
            url = f"http://localhost:{port}"
            screenshot_res = browser_screenshot(url, output_path=f"./logs/server_{port}.png")
            if open_browser_tab:
                try:
                    webbrowser.open(url)
                except Exception:
                    pass

            return {
                "success": True,
                "pid": proc.pid,
                "port": port,
                "url": url,
                "status": "ONLINE",
                "title": screenshot_res.get("title", "TaskManagerPro"),
                "screenshot": screenshot_res.get("screenshot_path"),
                "message": f"Server successfully launched and listening on http://localhost:{port} (PID {proc.pid}).",
            }

        except Exception as e:
            return {
                "success": False,
                "port": port,
                "status": "ERROR",
                "error": str(e),
                "message": f"Failed to launch server on port {port}: {str(e)}",
            }


_process_mgr: Optional[ProcessManager] = None


def get_process_manager() -> ProcessManager:
    """Get singleton ProcessManager instance."""
    global _process_mgr
    if _process_mgr is None:
        _process_mgr = ProcessManager()
    return _process_mgr
