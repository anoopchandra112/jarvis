"""Hybrid Memory Retrieval Engine for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.memory.markdown_memory import MarkdownMemory
from app.memory.qdrant import QdrantMemory


class MemoryRetrieval:
    """Combines hierarchical folder memory with semantic vector search."""

    def __init__(self, markdown_mem: MarkdownMemory, qdrant_mem: QdrantMemory) -> None:
        self.markdown_mem = markdown_mem
        self.qdrant_mem = qdrant_mem

    def retrieve(
        self,
        working_directory: str,
        query: Optional[str] = None,
        max_semantic_hits: int = 3,
    ) -> List[Dict[str, Any]]:
        """Retrieve relevant context from markdown files and Qdrant database."""
        results: List[Dict[str, Any]] = []

        # 1. Load hierarchical markdown memory
        md_memories = self.markdown_mem.load_hierarchical_memory(working_directory)
        for mem in md_memories:
            results.append({
                "type": "hierarchical_markdown",
                "path": mem.get("file_path"),
                "directory": mem.get("directory"),
                "level": mem.get("level"),
                "content": mem.get("content"),
                "sections": mem.get("sections"),
            })

        # 2. Semantic search if query provided
        if query:
            qdrant_hits = self.qdrant_mem.search(query, limit=max_semantic_hits)
            for hit in qdrant_hits:
                results.append({
                    "type": "semantic_memory",
                    "score": hit.get("score"),
                    "text": hit.get("text"),
                    "payload": hit.get("payload"),
                })

        return results
