"""Docker Integration Tools for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.runtime.terminal_manager import get_terminal_manager


def docker_ps() -> Dict[str, Any]:
    """List active Docker containers."""
    mgr = get_terminal_manager()
    res = mgr.execute_sync("docker ps --format '{{.ID}}\t{{.Names}}\t{{.Status}}\t{{.Ports}}'")
    return {
        "success": (res.get("exit_code") == 0),
        "output": res.get("stdout", "").strip(),
        "error": res.get("stderr", "") if res.get("exit_code") != 0 else None,
    }


def docker_compose_config(cwd: str) -> Dict[str, Any]:
    """Validate and render docker-compose configuration."""
    mgr = get_terminal_manager()
    res = mgr.execute_sync("docker compose config", cwd=cwd)
    return {
        "cwd": cwd,
        "valid": (res.get("exit_code") == 0),
        "config": res.get("stdout", ""),
        "error": res.get("stderr", "") if res.get("exit_code") != 0 else None,
    }


def docker_build(cwd: str, tag: Optional[str] = None) -> Dict[str, Any]:
    """Build a Dockerfile."""
    mgr = get_terminal_manager()
    cmd = f"docker build -t {tag} ." if tag else "docker build ."
    res = mgr.execute_sync(cmd, cwd=cwd, timeout_seconds=300)
    return {
        "cwd": cwd,
        "success": (res.get("exit_code") == 0),
        "output": res.get("stdout", "") + res.get("stderr", ""),
    }


def register_docker_tools(registry: Any) -> None:
    """Register docker tools with registry."""
    registry.register("docker_ps", docker_ps, "List Docker containers.", category="docker")
    registry.register("docker_compose_config", docker_compose_config, "Validate docker compose configuration.", category="docker")
    registry.register("docker_build", docker_build, "Build Docker image.", category="docker")
