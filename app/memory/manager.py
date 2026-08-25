"""Central Memory Manager for JARVIS."""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional
from app.config import get_config
from app.memory.markdown_memory import MarkdownMemory
from app.memory.qdrant import QdrantMemory
from app.memory.retrieval import MemoryRetrieval


class MemoryManager:
    """Unified coordinator for conversation, hierarchical markdown, and semantic vector memory."""

    def __init__(self) -> None:
        self.config = get_config()
        self.markdown = MarkdownMemory()
        self.qdrant = QdrantMemory()
        self.retrieval = MemoryRetrieval(self.markdown, self.qdrant)

    def load_context_for_task(self, target_directory: str, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """Load hierarchical and semantic memory context for a directory and query."""
        return self.retrieval.retrieve(working_directory=target_directory, query=query)

    def persist_task_outcome(
        self,
        task_id: str,
        working_directory: str,
        summary: str,
        changes: List[str],
        commands_run: List[str],
        research_notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Persist durable knowledge to both memory.md and Qdrant vector database."""
        result: Dict[str, Any] = {"markdown": None, "qdrant": False}

        # 1. Update memory.md
        if self.config.memory.markdown.auto_update and working_directory:
            updates = self.markdown.extract_durable_knowledge(summary, changes, commands_run)
            md_res = self.markdown.update_memory_file(working_directory, updates)
            result["markdown"] = md_res

        # 2. Store summary in Qdrant
        if self.config.memory.qdrant.enabled and summary:
            mem_text = f"Task: {summary}\nDirectory: {working_directory}\nChanges: {', '.join(changes)}\nResearch: {research_notes or 'None'}"
            q_res = self.qdrant.store_memory(
                memory_id=f"task_{task_id}_{uuid.uuid4().hex[:6]}",
                text=mem_text,
                metadata={
                    "task_id": task_id,
                    "directory": working_directory,
                    "summary": summary,
                },
            )
            result["qdrant"] = q_res

        return result


_memory_mgr: Optional[MemoryManager] = None


def get_memory_manager() -> MemoryManager:
    """Get singleton MemoryManager instance."""
    global _memory_mgr
    if _memory_mgr is None:
        _memory_mgr = MemoryManager()
    return _memory_mgr
