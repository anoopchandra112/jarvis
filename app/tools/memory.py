"""Memory Tools for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.memory.manager import get_memory_manager


def read_memory(path: str) -> Dict[str, Any]:
    """Read hierarchical memory context for a path."""
    mgr = get_memory_manager()
    context = mgr.load_context_for_task(path)
    return {"path": path, "memory_entries": context, "count": len(context)}


def update_memory(path: str, section: str, content: str) -> Dict[str, Any]:
    """Update a specific section in memory.md for a path."""
    mgr = get_memory_manager()
    res = mgr.markdown.update_memory_file(path, {section: content})
    return res


def search_memory(query: str, limit: int = 5) -> Dict[str, Any]:
    """Perform semantic search across stored memories."""
    mgr = get_memory_manager()
    hits = mgr.qdrant.search(query, limit=limit)
    return {"query": query, "hits": hits, "count": len(hits)}


def register_memory_tools(registry: Any) -> None:
    """Register memory tools with registry."""
    registry.register("read_memory", read_memory, "Read hierarchical memory.md files.", category="memory")
    registry.register("update_memory", update_memory, "Update section in memory.md.", category="memory")
    registry.register("search_memory", search_memory, "Semantic search across memory records.", category="memory")
