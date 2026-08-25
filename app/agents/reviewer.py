"""Reviewer Agent for Independent Verification and Testing."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.agents.base import BaseAgent
from app.core.state import JarvisState
from app.core.verifier import VerificationEngine


class ReviewerAgent(BaseAgent):
    """Independently verifies implementation quality, test suites, builds, and git diffs."""

    def __init__(self) -> None:
        super().__init__(name="reviewer", role="Verification & Review Agent")
        self.verifier = VerificationEngine()

    def run(self, state: JarvisState) -> Dict[str, Any]:
        """Perform independent verification and validate outcomes."""
        task_id = state.get("task_id", "task")
        cwd = state.get("working_directory") or self.config.workspace.root
        active_project = state.get("active_project")

        self.logger.log_event(task_id, self.name, "verification_start", {"cwd": cwd})

        # Run independent verification
        verification = self.verifier.verify_project(working_directory=cwd, project_metadata=active_project)

        passed = verification.get("passed", True)

        self.logger.log_event(task_id, self.name, "verification_completed", {
            "passed": passed,
            "checks_run": len(verification.get("checks", [])),
        })

        existing_verifications = list(state.get("verification_results", []))
        existing_verifications.append(verification)

        return {
            "verification_results": existing_verifications,
            "status": "VERIFYING",
        }
