"""Abstract Base Agent for JARVIS."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from app.config import get_config
from app.core.state import JarvisState
from app.runtime.logger import get_logger
from app.tools.registry import get_tool_registry


class BaseAgent(ABC):
    """Abstract base class for specialized JARVIS reasoning agents."""

    def __init__(self, name: str, role: str) -> None:
        self.name = name
        self.role = role
        self.config = get_config()
        self.logger = get_logger()
        self.tool_registry = get_tool_registry()

    @abstractmethod
    def run(self, state: JarvisState) -> Dict[str, Any]:
        """Execute agent's specific responsibility and return state update."""
        pass
