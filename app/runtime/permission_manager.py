"""Runtime Security & Permission Manager for JARVIS."""

from __future__ import annotations

import re
from typing import Any, Callable, Dict, List, Optional, Tuple
from app.config import get_config


class PermissionManager:
    """Enforces runtime security policies (AUTO, ASK, DENY) independently from LLM instructions."""

    def __init__(self) -> None:
        self.config = get_config()
        self._interactive_prompt_handler: Optional[Callable[[str, Dict[str, Any]], bool]] = None

    def set_interactive_handler(self, handler: Callable[[str, Dict[str, Any]], bool]) -> None:
        """Set a handler for user approval prompts when policy is ASK."""
        self._interactive_prompt_handler = handler

    def evaluate(self, operation: str, details: Optional[Dict[str, Any]] = None) -> Tuple[str, str]:
        """
        Evaluate permission for an operation.
        Returns (decision: "AUTO" | "ASK" | "DENY", reason: str).
        """
        details = details or {}
        perms_cfg = self.config.permissions

        # 1. Check Deny patterns first (Highest priority safety filter)
        forbidden_cat = perms_cfg.categories.get("forbidden")
        if forbidden_cat:
            patterns = forbidden_cat.patterns
            command_str = details.get("command", "") or details.get("path", "") or operation
            for pat in patterns:
                if re.search(re.escape(pat), command_str, re.IGNORECASE) or pat.lower() in command_str.lower():
                    return "DENY", f"Operation blocked by security policy: matches forbidden pattern '{pat}'."

        # 2. Check explicitly mapped categories
        for cat_name, category in perms_cfg.categories.items():
            if operation in category.operations:
                return category.policy.upper(), f"Matched category '{cat_name}' with policy {category.policy}"

        # 3. Fallback to default policy
        return perms_cfg.default_policy.upper(), f"Default policy {perms_cfg.default_policy}"

    def check_and_authorize(self, operation: str, details: Optional[Dict[str, Any]] = None) -> bool:
        """
        Check permission and prompt user if required.
        Returns True if authorized, False otherwise.
        """
        decision, reason = self.evaluate(operation, details)

        if decision == "DENY":
            return False

        if decision == "AUTO":
            return True

        if decision == "ASK":
            if self._interactive_prompt_handler:
                return self._interactive_prompt_handler(operation, details or {})
            # In non-interactive mode, default to granting if safe or denying destructive
            return False

        return False


_perm_instance: Optional[PermissionManager] = None


def get_permission_manager() -> PermissionManager:
    """Get singleton PermissionManager instance."""
    global _perm_instance
    if _perm_instance is None:
        _perm_instance = PermissionManager()
    return _perm_instance
