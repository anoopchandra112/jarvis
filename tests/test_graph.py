"""Tests for the complete LangGraph state machine."""

from app.core.graph import get_jarvis_graph
from app.core.state import create_initial_state


def test_langgraph_execution_flow() -> None:
    graph = get_jarvis_graph()
    assert graph is not None

    initial_state = create_initial_state(
        user_request="Inspect projects in current directory",
        conversation_id="conv_test_1",
        task_id="task_test_1",
        working_directory="D:\\JarvisDaemon_2.0",
    )

    final_state = graph.invoke(initial_state)

    assert final_state["status"] in ("COMPLETED", "FAILED")
    assert "final_response" in final_state
    assert len(final_state["final_response"]) > 0
    assert final_state["task_id"] == "task_test_1"
