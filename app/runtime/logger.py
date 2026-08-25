"""Structured logging system for JARVIS."""

from __future__ import annotations

import datetime
import json
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from app.config import get_config


class JarvisLogger:
    """Enterprise-grade structured logger for tasks, tool calls, and agent events."""

    def __init__(self) -> None:
        self.config = get_config()
        self.log_dir = Path(self.config.logging.directory)
        self._subscribers: List[Callable[[Dict[str, Any]], None]] = []

    def subscribe(self, callback: Callable[[Dict[str, Any]], None]) -> None:
        """Register a callback for real-time log event streaming (e.g. for CLI)."""
        self._subscribers.append(callback)

    def log_event(
        self,
        task_id: str,
        agent: str,
        event_type: str,
        details: Optional[Dict[str, Any]] = None,
        tool: Optional[str] = None,
        duration_ms: Optional[int] = None,
        error: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record a structured event and notify subscribers."""
        now = datetime.datetime.now(datetime.timezone.utc)
        payload: Dict[str, Any] = {
            "timestamp": now.isoformat(),
            "task_id": task_id,
            "agent": agent,
            "event": event_type,
            "tool": tool,
            "duration_ms": duration_ms,
            "details": self._sanitize(details or {}),
            "error": error,
        }

        # Dispatch to subscribers
        for sub in self._subscribers:
            try:
                sub(payload)
            except Exception:
                pass

        # Write to JSONL if enabled
        if self.config.logging.log_events_to_file:
            self._write_to_disk(now, task_id, payload)

        return payload

    def _sanitize(self, data: Any) -> Any:
        """Recursively mask secrets and sensitive tokens."""
        if not self.config.logging.mask_secrets:
            return data

        secret_patterns = [
            r"sk-[a-zA-Z0-9_-]{20,}",
            r"AIza[0-9A-Za-z-_]{35}",
            r"ghp_[a-zA-Z0-9]{36}",
            r"bearer\s+[a-zA-Z0-9_.-]{20,}",
        ]

        if isinstance(data, str):
            sanitized = data
            for pat in secret_patterns:
                sanitized = re.sub(pat, "[REDACTED_SECRET]", sanitized, flags=re.IGNORECASE)
            return sanitized
        elif isinstance(data, dict):
            return {
                k: "[REDACTED_KEY]" if any(s in k.lower() for s in ["key", "secret", "password", "token"])
                else self._sanitize(v)
                for k, v in data.items()
            }
        elif isinstance(data, list):
            return [self._sanitize(item) for item in data]
        return data

    def _write_to_disk(self, timestamp: datetime.datetime, task_id: str, payload: Dict[str, Any]) -> None:
        """Append log event to date-partitioned and global JSONL files."""
        try:
            year = timestamp.strftime("%Y")
            month = timestamp.strftime("%m")
            day = timestamp.strftime("%d")

            target_dir = self.log_dir / year / month / day
            target_dir.mkdir(parents=True, exist_ok=True)
            self.log_dir.mkdir(parents=True, exist_ok=True)

            line = json.dumps(payload) + "\n"

            # 1. Task-specific log
            log_file = target_dir / f"events_{task_id}.jsonl"
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(line)

            # 2. Daily consolidated log
            daily_file = target_dir / "events.jsonl"
            with open(daily_file, "a", encoding="utf-8") as f:
                f.write(line)

            # 3. Global latest stream
            latest_file = self.log_dir / "latest_events.jsonl"
            with open(latest_file, "a", encoding="utf-8") as f:
                f.write(line)
        except Exception:
            pass


_logger_instance: Optional[JarvisLogger] = None


def get_logger() -> JarvisLogger:
    """Get the singleton logger instance."""
    global _logger_instance
    if _logger_instance is None:
        _logger_instance = JarvisLogger()
    return _logger_instance
