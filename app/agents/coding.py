"""Coding Agent for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, Optional
from app.agents.base import BaseAgent
from app.core.prompt_builder import WorkerPromptBuilder
from app.core.state import JarvisState
from app.core.verifier import VerificationEngine
from app.workers.agy import AgyWorker
from app.workers.integrated_terminal import IntegratedTerminalWorker


class CodingAgent(BaseAgent):
    """Coordinates code changes by constructing structured worker prompts and executing autonomous agent workers."""

    def __init__(self) -> None:
        super().__init__(name="coding", role="Implementation Coordinator Agent")
        self.worker = self._init_worker()
        self.verifier = VerificationEngine()

    def _init_worker(self) -> Any:
        """Initialize designated autonomous coding worker."""
        worker_type = self.config.agents.get("coding", {}).worker or self.config.workers.get("default_worker", "agy")
        if worker_type == "agy":
            return AgyWorker()
        elif worker_type == "integrated_terminal":
            return IntegratedTerminalWorker()
        return AgyWorker()

    def run(self, state: JarvisState) -> Dict[str, Any]:
        """Prepare worker prompt, execute terminal task, and capture result."""
        task_id = state.get("task_id", "task")
        cwd = state.get("working_directory") or self.config.workspace.root
        plan = state.get("plan", [])

        # Find active step description
        step_desc = next((s.get("description") for s in plan if s.get("assigned_agent") == "coding" and s.get("status") == "pending"), None)

        # 1. Build structured prompt
        worker_prompt = WorkerPromptBuilder.build_prompt(state, step_description=step_desc)

        self.logger.log_event(task_id, self.name, "worker_launch", {"cwd": cwd, "worker": self.worker.name})

        # 2. Execute via autonomous worker (AgyWorker or IntegratedTerminalWorker)
        if hasattr(self.worker, "execute_prompt_sync"):
            exec_res = self.worker.execute_prompt_sync(worker_prompt, cwd=cwd, timeout_seconds=300)
        else:
            exec_res = self.worker.execute_task(worker_prompt, timeout_seconds=300)

        output = (exec_res.get("stdout") or "") + "\n" + (exec_res.get("stderr") or "")

        # 3. Parse worker report
        parsed_report = self.verifier.parse_worker_result(output)

        self.logger.log_event(task_id, self.name, "worker_finished", {
            "status": parsed_report.get("status"),
            "changes_count": len(parsed_report.get("changes", [])),
        })

        return {
            "worker_prompt": worker_prompt,
            "worker_output": output,
            "worker_report": parsed_report,
            "status": "EXECUTING",
        }
