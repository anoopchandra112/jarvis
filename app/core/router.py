"""Routing Logic and Conditional Edge Evaluation for LangGraph."""

from __future__ import annotations

from typing import Any, Dict, Literal
from app.config import get_config
from app.core.state import JarvisState


class TaskRouter:
    """Evaluates state conditions for graph transitions."""

    def __init__(self) -> None:
        self.config = get_config()

    def route_after_planning(self, state: JarvisState) -> Literal["research_node", "project_node", "coding_node", "computer_node", "supervisor_node"]:
        """Determine next node based on planner decisions."""
        plan = state.get("plan", [])
        if not plan:
            return "supervisor_node"

        # Check if research is pending
        has_research = any(s.get("assigned_agent") == "research" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_research:
            return "research_node"

        # Check if project discovery is pending
        has_project = any(s.get("assigned_agent") == "project" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_project:
            return "project_node"

        # Check if coding is pending
        has_coding = any(s.get("assigned_agent") == "coding" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_coding:
            return "coding_node"

        # Check if computer action is pending
        has_comp = any(s.get("assigned_agent") == "computer" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_comp:
            return "computer_node"

        return "supervisor_node"

    def route_after_research(self, state: JarvisState) -> Literal["project_node", "coding_node", "supervisor_node"]:
        """Determine next step after research completion."""
        plan = state.get("plan", [])
        has_project = any(s.get("assigned_agent") == "project" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_project:
            return "project_node"

        has_coding = any(s.get("assigned_agent") == "coding" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_coding:
            return "coding_node"

        return "supervisor_node"

    def route_after_project(self, state: JarvisState) -> Literal["coding_node", "computer_node", "supervisor_node"]:
        """Determine next step after project discovery."""
        plan = state.get("plan", [])
        has_coding = any(s.get("assigned_agent") == "coding" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_coding:
            return "coding_node"

        has_comp = any(s.get("assigned_agent") == "computer" and s.get("status", "pending") in ("pending", None) for s in plan)
        if has_comp:
            return "computer_node"

        return "supervisor_node"

    def route_after_execution(self, state: JarvisState) -> Literal["verifier_node", "supervisor_node"]:
        """Check if verification is required after execution."""
        plan = state.get("plan", [])
        has_verify = any(s.get("assigned_agent") == "reviewer" for s in plan)
        if has_verify or state.get("worker_report"):
            return "verifier_node"
        return "supervisor_node"

    def route_after_verification(self, state: JarvisState) -> Literal["supervisor_node", "replan_node"]:
        """Check if verification succeeded or replanning is required."""
        verifications = state.get("verification_results", [])
        worker_report = state.get("worker_report") or {}
        retry_count = state.get("retry_count", 0)

        # If worker reported failure or verifications failed, evaluate retry
        failed = (worker_report.get("status") == "FAILED") or any(not v.get("passed", True) for v in verifications)

        if failed and retry_count < self.config.execution.max_retries:
            return "replan_node"

        return "supervisor_node"
