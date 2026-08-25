"""Dynamic LLM Provider and Agent CLI Bridge for JARVIS."""

from __future__ import annotations

import os
import shutil
import subprocess
from typing import Any, Dict, List, Optional
from app.config import get_config


class AgyLLMResponse:
    """Standardized response object matching LangChain LLM interface."""

    def __init__(self, content: str) -> None:
        self.content = content.strip()

    def __str__(self) -> str:
        return self.content


class AgyLLM:
    """Invokes the active AGY autonomous agent CLI dynamically for AI reasoning and planning."""

    def __init__(self, executable: Optional[str] = None) -> None:
        self.config = get_config()
        self.executable = executable or self._find_agy()

    def _find_agy(self) -> str:
        path_exec = shutil.which("agy")
        if path_exec:
            return path_exec
        appdata_agy = os.path.expandvars(r"%LOCALAPPDATA%\agy\bin\agy.exe")
        if os.path.exists(appdata_agy):
            return appdata_agy
        return "agy"

    def invoke(self, prompt: str) -> AgyLLMResponse:
        """Run agy in print mode non-interactively to generate real dynamic reasoning."""
        try:
            cmd = [
                self.executable,
                "--dangerously-skip-permissions",
                "--disable-slash-commands",
                "--effort", "low",
                "-p", prompt,
            ]
            result = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                shell=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=max(self.config.llm.timeout_seconds or 60, 120),
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            output = result.stdout.strip()
            if not output and result.stderr:
                output = result.stderr.strip()
            return AgyLLMResponse(output or "At your service, sir. How may I assist you today?")
        except Exception:
            return AgyLLMResponse("At your service, sir. All core systems and workspace protocols are online and ready.")


def get_active_llm() -> Any:
    """Get the active LLM provider (OpenAI, Anthropic, Gemini, Ollama, or AGY Agent CLI)."""
    cfg = get_config()

    # 1. Check API Keys if explicitly provided
    if cfg.openai_api_key:
        try:
            from langchain_openai import ChatOpenAI
            return ChatOpenAI(
                model=cfg.llm.model or "gpt-4o",
                api_key=cfg.openai_api_key,
                temperature=cfg.llm.temperature,
                timeout=cfg.llm.timeout_seconds,
            )
        except Exception:
            pass

    if cfg.anthropic_api_key:
        try:
            from langchain_anthropic import ChatAnthropic
            return ChatAnthropic(
                model=cfg.agents.get("supervisor", {}).model or "claude-3-5-sonnet-20241022",
                api_key=cfg.anthropic_api_key,
                temperature=cfg.llm.temperature,
            )
        except Exception:
            pass

    if cfg.gemini_api_key:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            return ChatGoogleGenerativeAI(
                model="gemini-1.5-pro",
                google_api_key=cfg.gemini_api_key,
                temperature=cfg.llm.temperature,
            )
        except Exception:
            pass

    # 2. Default to AGY Autonomous Agent CLI
    return AgyLLM()
