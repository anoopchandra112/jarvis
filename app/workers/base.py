"""Abstract Base Worker Interface for JARVIS."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class AgentWorker(ABC):
    """Abstract interface for execution workers."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def start(self, cwd: str) -> None:
        """Start worker session in the given working directory."""
        pass

    @abstractmethod
    def send_prompt(self, prompt: str) -> None:
        """Send task prompt to worker."""
        pass

    @abstractmethod
    def read_output(self) -> str:
        """Read latest output stream from worker."""
        pass

    @abstractmethod
    def get_status(self) -> str:
        """Get status of worker ('idle', 'running', 'completed', 'failed')."""
        pass

    @abstractmethod
    def stop(self) -> None:
        """Stop/terminate worker process."""
        pass
