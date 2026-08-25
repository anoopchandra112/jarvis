"""Tests for JARVIS state initialization and prompt builder."""

from app.core.prompt_builder import WorkerPromptBuilder
from app.core.state import create_initial_state


def test_initial_state_creation() -> None:
    state = create_initial_state(
        user_request="Refactor API endpoints",
        conversation_id="conv_123",
        task_id="task_456",
        working_directory="E:\\web\\project-a",
    )
    assert state["user_request"] == "Refactor API endpoints"
    assert state["conversation_id"] == "conv_123"
    assert state["task_id"] == "task_456"
    assert state["working_directory"] == "E:\\web\\project-a"
    assert state["status"] == "INIT"
    assert state["plan"] == []


def test_worker_prompt_builder() -> None:
    state = create_initial_state(
        user_request="Add JWT authentication",
        conversation_id="conv_1",
        task_id="task_1",
        working_directory="E:\\web\\api",
    )
    state["active_project"] = {
        "name": "api-service",
        "path": "E:\\web\\api",
        "languages": ["Python"],
        "frameworks": ["FastAPI"],
        "has_git": True,
        "has_docker": True,
    }

    prompt = WorkerPromptBuilder.build_prompt(state)
    assert "=== JARVIS WORKER EXECUTION CONTRACT ===" in prompt
    assert "[ROLE]" in prompt
    assert "[OBJECTIVE]" in prompt
    assert "Add JWT authentication" in prompt
    assert "[WORKING DIRECTORY]" in prompt
    assert "E:\\web\\api" in prompt
    assert "[PROJECT CONTEXT]" in prompt
    assert "FastAPI" in prompt
    assert "JARVIS_RESULT" in prompt
