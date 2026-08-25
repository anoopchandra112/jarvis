"""Central Tool Registry with Permission Enforcement for JARVIS."""

from __future__ import annotations

import inspect
import time
from typing import Any, Callable, Dict, List, Optional
from app.runtime.logger import get_logger
from app.runtime.permission_manager import get_permission_manager


class ToolRegistry:
    """Central registry for discovering, inspecting, and executing tools."""

    def __init__(self) -> None:
        self._tools: Dict[str, Dict[str, Any]] = {}
        self.permission_manager = get_permission_manager()
        self.logger = get_logger()

    def register(
        self,
        name: str,
        func: Callable[..., Any],
        description: str = "",
        category: str = "general",
        parameters: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Register a tool callable."""
        self._tools[name] = {
            "name": name,
            "func": func,
            "description": description or (inspect.getdoc(func) or ""),
            "category": category,
            "parameters": parameters or {},
        }

    def get_tool(self, name: str) -> Optional[Dict[str, Any]]:
        """Retrieve tool metadata by name."""
        return self._tools.get(name)

    def list_tools(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all registered tools, optionally filtered by category."""
        if category:
            return [t for t in self._tools.values() if t["category"] == category]
        return list(self._tools.values())

    def execute(
        self,
        tool_name: str,
        arguments: Dict[str, Any],
        task_id: str = "default_task",
        agent_name: str = "agent",
    ) -> Dict[str, Any]:
        """Execute a tool with runtime permission validation and structured logging."""
        tool_meta = self._tools.get(tool_name)
        if not tool_meta:
            err = f"Tool '{tool_name}' is not registered."
            self.logger.log_event(task_id, agent_name, "tool_error", {"arguments": arguments}, tool=tool_name, error=err)
            return {"success": False, "error": err}

        # Check permissions
        authorized = self.permission_manager.check_and_authorize(tool_name, arguments)
        if not authorized:
            err = f"Execution of tool '{tool_name}' was denied by security policy."
            self.logger.log_event(task_id, agent_name, "tool_denied", {"arguments": arguments}, tool=tool_name, error=err)
            return {"success": False, "error": err, "permission_denied": True}

        start_time = time.time()
        try:
            func = tool_meta["func"]
            res = func(**arguments)
            duration_ms = int((time.time() - start_time) * 1000)
            self.logger.log_event(task_id, agent_name, "tool_call", {"arguments": arguments, "result": str(res)[:500]}, tool=tool_name, duration_ms=duration_ms)
            return {"success": True, "result": res, "duration_ms": duration_ms}
        except Exception as e:
            duration_ms = int((time.time() - start_time) * 1000)
            err = str(e)
            self.logger.log_event(task_id, agent_name, "tool_error", {"arguments": arguments}, tool=tool_name, duration_ms=duration_ms, error=err)
            return {"success": False, "error": err, "duration_ms": duration_ms}


_tool_registry: Optional[ToolRegistry] = None


def get_tool_registry() -> ToolRegistry:
    """Get singleton ToolRegistry instance."""
    global _tool_registry
    if _tool_registry is None:
        _tool_registry = ToolRegistry()
        _register_builtin_tools(_tool_registry)
    return _tool_registry


def _register_builtin_tools(registry: ToolRegistry) -> None:
    """Lazily import and register built-in tool suites."""
    from app.tools.filesystem import register_filesystem_tools
    from app.tools.terminal import register_terminal_tools
    from app.tools.git import register_git_tools
    from app.tools.web import register_web_tools
    from app.tools.browser import register_browser_tools
    from app.tools.docker import register_docker_tools
    from app.tools.python import register_python_tools
    from app.tools.memory import register_memory_tools

    register_filesystem_tools(registry)
    register_terminal_tools(registry)
    register_git_tools(registry)
    register_web_tools(registry)
    register_browser_tools(registry)
    register_docker_tools(registry)
    register_python_tools(registry)
    register_memory_tools(registry)
