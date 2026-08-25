"""Sub-task Executor coordinating agents and tool invocations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.agents.coding import CodingAgent
from app.agents.computer import ComputerAgent
from app.agents.project import ProjectAgent
from app.agents.research import ResearchAgent
from app.agents.reviewer import ReviewerAgent
from app.agents.supervisor import SupervisorAgent
from app.config import get_config
from app.core.state import JarvisState
from app.runtime.logger import get_logger


class TaskExecutor:
    """Coordinates execution of specialized agent nodes."""

    def __init__(self) -> None:
        self.config = get_config()
        self.logger = get_logger()
        self.research_agent = ResearchAgent()
        self.project_agent = ProjectAgent()
        self.coding_agent = CodingAgent()
        self.computer_agent = ComputerAgent()
        self.reviewer_agent = ReviewerAgent()
        self.supervisor_agent = SupervisorAgent()

    def execute_research(self, state: JarvisState) -> Dict[str, Any]:
        """Execute research stage."""
        return self.research_agent.run(state)

    def execute_project_discovery(self, state: JarvisState) -> Dict[str, Any]:
        """Execute project and context discovery stage."""
        return self.project_agent.run(state)

    def execute_coding(self, state: JarvisState) -> Dict[str, Any]:
        """Execute coding stage."""
        return self.coding_agent.run(state)

    def execute_computer(self, state: JarvisState) -> Dict[str, Any]:
        """Execute computer/system stage."""
        return self.computer_agent.run(state)

    def execute_verification(self, state: JarvisState) -> Dict[str, Any]:
        """Execute independent verification stage."""
        return self.reviewer_agent.run(state)

    def execute_supervisor(self, state: JarvisState) -> Dict[str, Any]:
        """Execute supervisor memory update and final report stage."""
        return self.supervisor_agent.run(state)
