"""LangGraph state representation for JARVIS core."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from typing_extensions import TypedDict


class PlanStep(TypedDict, total=False):
    step_id: int
    title: str
    description: str
    assigned_agent: str  # "project", "research", "coding", "computer", "reviewer"
    status: str  # "pending", "in_progress", "completed", "failed", "skipped"
    result: Optional[str]


class JarvisState(TypedDict, total=False):
    """Complete LangGraph State for JARVIS."""

    # Task & Conversation Identifiers
    user_request: str
    conversation_id: str
    task_id: str

    # Planning & Objectives
    objective: str
    plan: List[Dict[str, Any]]
    current_step_index: int
    current_step: str

    # Context & Working Environment
    working_directory: Optional[str]
    active_project: Optional[Dict[str, Any]]

    # Discovery & State
    discovered_files: List[str]
    discovered_projects: List[Dict[str, Any]]

    # Agent & Tool Outputs
    research_results: List[Dict[str, Any]]
    agent_results: List[Dict[str, Any]]
    tool_results: List[Dict[str, Any]]

    # Active Execution Units
    active_agents: List[str]
    active_terminals: List[Dict[str, Any]]

    # Memory & Skills Context
    memory_context: List[Dict[str, Any]]
    skills_context: List[Dict[str, Any]]

    # Security & Policy
    permissions: Dict[str, Any]

    # Diagnostics & Verification
    errors: List[str]
    warnings: List[str]
    verification_results: List[Dict[str, Any]]

    # Worker Execution Context
    worker_prompt: str
    worker_output: str
    worker_report: Optional[Dict[str, Any]]

    # Execution Lifecycle
    retry_count: int
    is_conversational: bool
    status: str  # "INIT", "PLANNING", "RESEARCHING", "SCANNING", "EXECUTING", "VERIFYING", "REPLANNING", "COMPLETED", "FAILED"
    final_response: str

    # Message / History Stream
    messages: List[Dict[str, Any]]


def create_initial_state(
    user_request: str,
    conversation_id: str,
    task_id: str,
    working_directory: Optional[str] = None,
) -> JarvisState:
    """Create a clean initial state for a new JARVIS task."""
    return {
        "user_request": user_request,
        "conversation_id": conversation_id,
        "task_id": task_id,
        "objective": "",
        "plan": [],
        "current_step_index": 0,
        "current_step": "init",
        "working_directory": working_directory,
        "active_project": None,
        "discovered_files": [],
        "discovered_projects": [],
        "research_results": [],
        "agent_results": [],
        "tool_results": [],
        "active_agents": [],
        "active_terminals": [],
        "memory_context": [],
        "skills_context": [],
        "permissions": {},
        "errors": [],
        "warnings": [],
        "verification_results": [],
        "worker_prompt": "",
        "worker_output": "",
        "worker_report": None,
        "retry_count": 0,
        "is_conversational": False,
        "status": "INIT",
        "final_response": "",
        "messages": [],
    }
