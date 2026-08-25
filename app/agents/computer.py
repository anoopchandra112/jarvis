"""Computer Agent for Desktop, OS, Network, and Browser Automation."""

from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional
from app.agents.base import BaseAgent
from app.core.state import JarvisState
from app.tools.browser import browser_open, browser_screenshot, check_port_listening, http_health_probe
from app.tools.python import environment_info


class ComputerAgent(BaseAgent):
    """Executes operating system operations, environment checks, and browser/network automation."""

    def __init__(self) -> None:
        super().__init__(name="computer", role="System & Desktop Automation Agent")

    def run(self, state: JarvisState) -> Dict[str, Any]:
        """Perform system diagnostics, network probes, or Playwright browser tasks based on user directive."""
        task_id = state.get("task_id", "task")
        user_request = state.get("user_request", "")
        objective = state.get("objective") or user_request
        cwd = state.get("working_directory") or self.config.workspace.root

        self.logger.log_event(task_id, self.name, "computer_action_start", {"request": user_request, "cwd": cwd})

        agent_results = []

        # 1. Detect if checking a URL or Port
        url_match = re.search(r'(https?://[^\s\'"]+)', f"{user_request} {objective}")
        port_match = re.search(r'\b(port\s*[:=]?\s*|:\s*)(\d{2,5})\b', f"{user_request} {objective}", re.IGNORECASE)

        url = url_match.group(1) if url_match else None
        port = int(port_match.group(2)) if port_match else None

        # Check if URL implies a port (e.g. http://localhost:5001)
        if url and not port:
            port_in_url = re.search(r':(\d{2,5})', url)
            if port_in_url:
                port = int(port_in_url.group(1))

        # Check if user wants to start / run the application server
        req_clean = f"{user_request} {objective}".lower()
        wants_server_start = any(k in req_clean for k in ["start server", "run the app", "run app", "launch server", "restart", "start the app", "open the 5001", "open port", "serve"])

        # Determine target directory
        target_dir = cwd
        if "task_manager_app" in req_clean or not (os.path.exists(target_dir) and (os.path.exists(os.path.join(target_dir, "backend")) or os.path.exists(os.path.join(target_dir, "package.json")))):
            # Check default projects directory
            candidate = r"E:\projects\web\task_manager_app"
            if os.path.exists(candidate):
                target_dir = candidate

        if wants_server_start:
            from app.runtime.process_manager import get_process_manager
            pm = get_process_manager()
            server_res = pm.start_server_process(target_dir=target_dir, port=port or 5001)
            agent_results.append({
                "agent": "computer",
                "action": "start_server",
                "target_dir": target_dir,
                "target_port": port or 5001,
                "result": server_res,
            })
            self.logger.log_event(task_id, self.name, "server_start", server_res)
            target_url = server_res.get("url") or f"http://localhost:{port or 5001}"
            port = server_res.get("port") or port or 5001

        # If port was found, test port connectivity
        port_probe_res = None
        if port:
            port_probe_res = check_port_listening(port=port)
            agent_results.append({
                "agent": "computer",
                "action": "check_port",
                "target_port": port,
                "result": port_probe_res,
            })
            self.logger.log_event(task_id, self.name, "port_probe", port_probe_res)

        # If URL or local server was requested, run real HTTP health probe
        http_probe_res = None
        target_url = url or (f"http://127.0.0.1:{port}" if port else None)
        if target_url:
            http_probe_res = http_health_probe(target_url)
            agent_results.append({
                "agent": "computer",
                "action": "http_health_probe",
                "target_url": target_url,
                "result": http_probe_res,
            })
            self.logger.log_event(task_id, self.name, "http_probe", http_probe_res)

            # If endpoint is active and browser check requested, test with Playwright
            if http_probe_res.get("is_online"):
                screenshot_path = f"./logs/screenshot_{port or 80}.png"
                browser_res = browser_screenshot(target_url, output_path=screenshot_path)
                agent_results.append({
                    "agent": "computer",
                    "action": "browser_screenshot",
                    "target_url": target_url,
                    "result": browser_res,
                })
                self.logger.log_event(task_id, self.name, "browser_check", browser_res)

        # 2. General environment info
        env_details = environment_info()
        agent_results.append({
            "agent": "computer",
            "action": "system_info",
            "details": env_details,
        })

        return {
            "agent_results": agent_results,
            "status": "EXECUTING",
        }
