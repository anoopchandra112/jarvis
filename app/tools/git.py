"""Git Integration Tools for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.runtime.terminal_manager import get_terminal_manager


def git_status(cwd: str) -> Dict[str, Any]:
    """Get current Git working tree status."""
    mgr = get_terminal_manager()
    res = mgr.execute_sync("git status --short", cwd=cwd)
    return {
        "cwd": cwd,
        "is_git": (res.get("exit_code") == 0),
        "status": res.get("stdout", "").strip(),
        "error": res.get("stderr", "") if res.get("exit_code") != 0 else None,
    }


def git_diff(cwd: str, staged: bool = False) -> Dict[str, Any]:
    """Show unstaged or staged Git diff."""
    mgr = get_terminal_manager()
    cmd = "git diff --cached" if staged else "git diff"
    res = mgr.execute_sync(cmd, cwd=cwd)
    return {
        "cwd": cwd,
        "staged": staged,
        "diff": res.get("stdout", ""),
        "error": res.get("stderr", "") if res.get("exit_code") != 0 else None,
    }


def git_log(cwd: str, limit: int = 10) -> Dict[str, Any]:
    """Retrieve recent Git commits."""
    mgr = get_terminal_manager()
    res = mgr.execute_sync(f"git log -n {limit} --oneline", cwd=cwd)
    return {
        "cwd": cwd,
        "commits": res.get("stdout", "").strip().splitlines(),
        "error": res.get("stderr", "") if res.get("exit_code") != 0 else None,
    }


def git_branch(cwd: str) -> Dict[str, Any]:
    """List git branches and current branch."""
    mgr = get_terminal_manager()
    res = mgr.execute_sync("git branch", cwd=cwd)
    return {
        "cwd": cwd,
        "output": res.get("stdout", "").strip(),
        "error": res.get("stderr", "") if res.get("exit_code") != 0 else None,
    }


def git_checkout(cwd: str, branch: str) -> Dict[str, Any]:
    """Checkout or switch branch."""
    mgr = get_terminal_manager()
    res = mgr.execute_sync(f"git checkout {branch}", cwd=cwd)
    return {
        "cwd": cwd,
        "branch": branch,
        "success": (res.get("exit_code") == 0),
        "output": res.get("stdout", "") + res.get("stderr", ""),
    }


def git_commit(cwd: str, message: str, add_all: bool = True) -> Dict[str, Any]:
    """Stage files and create a git commit."""
    mgr = get_terminal_manager()
    if add_all:
        mgr.execute_sync("git add -A", cwd=cwd)

    # Safe quoting for message
    safe_msg = message.replace('"', '\\"')
    res = mgr.execute_sync(f'git commit -m "{safe_msg}"', cwd=cwd)
    return {
        "cwd": cwd,
        "success": (res.get("exit_code") == 0),
        "output": res.get("stdout", "") + res.get("stderr", ""),
    }


def register_git_tools(registry: Any) -> None:
    """Register git tools with the registry."""
    registry.register("git_status", git_status, "Get git working tree status.", category="git")
    registry.register("git_diff", git_diff, "Get unstaged or staged git diff.", category="git")
    registry.register("git_log", git_log, "Retrieve recent git commits.", category="git")
    registry.register("git_branch", git_branch, "List git branches.", category="git")
    registry.register("git_checkout", git_checkout, "Switch branch.", category="git")
    registry.register("git_commit", git_commit, "Create a git commit.", category="git")
