"""LangGraph Execution Graph Assembly for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, Optional
from langgraph.graph import END, START, StateGraph
from app.config import get_config
from app.core.executor import TaskExecutor
from app.core.planner import TaskPlanner
from app.core.router import TaskRouter
from app.core.state import JarvisState
from app.memory.manager import get_memory_manager
from app.skills.selector import SkillSelector


class JarvisGraph:
    """Builds and compiles the master LangGraph workflow for JARVIS."""

    def __init__(self) -> None:
        self.config = get_config()
        self.planner = TaskPlanner()
        self.router = TaskRouter()
        self.executor = TaskExecutor()
        self.memory_manager = get_memory_manager()
        self.skill_selector = SkillSelector()
        self.graph = self._build_graph()

    def _build_graph(self) -> Any:
        """Construct the LangGraph StateGraph."""
        builder = StateGraph(JarvisState)

        # Register nodes
        builder.add_node("load_context_node", self._load_context_node)
        builder.add_node("planner_node", self._planner_node)
        builder.add_node("research_node", self._research_node)
        builder.add_node("project_node", self._project_node)
        builder.add_node("coding_node", self._coding_node)
        builder.add_node("computer_node", self._computer_node)
        builder.add_node("verifier_node", self._verifier_node)
        builder.add_node("replan_node", self._replan_node)
        builder.add_node("supervisor_node", self._supervisor_node)

        # Edges
        builder.add_edge(START, "load_context_node")
        builder.add_edge("load_context_node", "planner_node")

        # Routing from planner
        builder.add_conditional_edges(
            "planner_node",
            self.router.route_after_planning,
            {
                "research_node": "research_node",
                "project_node": "project_node",
                "coding_node": "coding_node",
                "computer_node": "computer_node",
                "supervisor_node": "supervisor_node",
            },
        )

        # Routing from research
        builder.add_conditional_edges(
            "research_node",
            self.router.route_after_research,
            {
                "project_node": "project_node",
                "coding_node": "coding_node",
                "supervisor_node": "supervisor_node",
            },
        )

        # Routing from project discovery
        builder.add_conditional_edges(
            "project_node",
            self.router.route_after_project,
            {
                "coding_node": "coding_node",
                "computer_node": "computer_node",
                "supervisor_node": "supervisor_node",
            },
        )

        # Coding transitions to verification
        builder.add_edge("coding_node", "verifier_node")
        builder.add_edge("computer_node", "supervisor_node")

        # Routing from verifier (PASS -> supervisor, FAIL -> replan)
        builder.add_conditional_edges(
            "verifier_node",
            self.router.route_after_verification,
            {
                "supervisor_node": "supervisor_node",
                "replan_node": "replan_node",
            },
        )

        # Replan returns to coding
        builder.add_edge("replan_node", "coding_node")

        # Supervisor completes task
        builder.add_edge("supervisor_node", END)

        return builder.compile()

    # Node Implementations
    def _load_context_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 1: Load hierarchical memory and active environment context."""
        cwd = state.get("working_directory") or self.config.workspace.root
        user_req = state.get("user_request", "")

        memory_ctx = self.memory_manager.load_context_for_task(cwd, query=user_req)

        # Select relevant skills
        skills = self.skill_selector.select_skills(task_description=user_req)
        skills_dicts = [{"name": s.name, "purpose": s.purpose, "instructions": s.instructions} for s in skills]

        return {
            "working_directory": cwd,
            "memory_context": memory_ctx,
            "skills_context": skills_dicts,
            "status": "INIT",
        }

    def _planner_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 2: Plan tasks and decompose into steps."""
        plan_res = self.planner.create_plan(state)
        return {
            "objective": plan_res.get("objective", state.get("user_request", "")),
            "plan": plan_res.get("plan", []),
            "is_conversational": plan_res.get("is_conversational", False),
            "status": "PLANNING",
        }

    def _mark_step_completed(self, plan: List[Dict[str, Any]], agent_name: str) -> List[Dict[str, Any]]:
        """Mark the active step for an agent as completed."""
        new_plan = []
        marked = False
        for s in plan:
            if not marked and s.get("assigned_agent") == agent_name and s.get("status", "pending") in ("pending", None):
                s_copy = dict(s)
                s_copy["status"] = "completed"
                new_plan.append(s_copy)
                marked = True
            else:
                new_plan.append(dict(s))
        return new_plan

    def _research_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 3: Execute web/technical research."""
        res = self.executor.execute_research(state)
        res["plan"] = self._mark_step_completed(state.get("plan", []), "research")
        return res

    def _project_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 4: Execute project discovery and tech stack identification."""
        res = self.executor.execute_project_discovery(state)
        res["plan"] = self._mark_step_completed(state.get("plan", []), "project")
        return res

    def _coding_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 5: Execute coding tasks via integrated terminal worker."""
        res = self.executor.execute_coding(state)
        res["plan"] = self._mark_step_completed(state.get("plan", []), "coding")
        return res

    def _computer_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 6: Execute OS/computer automation tasks."""
        res = self.executor.execute_computer(state)
        res["plan"] = self._mark_step_completed(state.get("plan", []), "computer")
        return res

    def _verifier_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 7: Execute independent verification and tests."""
        res = self.executor.execute_verification(state)
        res["plan"] = self._mark_step_completed(state.get("plan", []), "reviewer")
        return res

    def _replan_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 8: Replan after failure."""
        retry_count = state.get("retry_count", 0) + 1
        worker_report = state.get("worker_report") or {}
        reason = worker_report.get("errors") or "Verification test suite failed."

        replan_res = self.planner.replan(state, failure_reason=str(reason))

        return {
            "retry_count": retry_count,
            "plan": replan_res.get("plan", []),
            "status": "REPLANNING",
        }

    def _supervisor_node(self, state: JarvisState) -> Dict[str, Any]:
        """Node 9: Persist durable memory and produce final report."""
        return self.executor.execute_supervisor(state)


_graph_instance: Optional[JarvisGraph] = None


def get_jarvis_graph() -> Any:
    """Get compiled LangGraph executable workflow."""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = JarvisGraph()
    return _graph_instance.graph
