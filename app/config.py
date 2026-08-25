"""Configuration management for JARVIS."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkspaceConfig(BaseModel):
    root: str = "E:\\"
    allowed_drives: List[str] = Field(default_factory=lambda: ["C:\\", "D:\\", "E:\\"])
    default_project_scan_depth: int = 3
    memory_file_name: str = "memory.md"


class LLMConfig(BaseModel):
    provider: str = "openai"  # "openai", "anthropic", "google", "ollama", "mock"
    model: str = "gpt-4o"
    temperature: float = 0.1
    max_tokens: int = 4096
    timeout_seconds: int = 60


class AgentConfig(BaseModel):
    name: str = ""
    role: str = ""
    description: str = ""
    model: Optional[str] = None
    max_steps: int = 25
    capabilities: List[str] = Field(default_factory=list)
    tools: List[str] = Field(default_factory=list)
    worker: Optional[str] = None
    max_repair_loops: int = 3
    auto_verify: bool = True
    max_sources: int = 5
    timeout_seconds: int = 45


class WorkerConfig(BaseModel):
    executable: str = "powershell.exe"
    arguments: List[str] = Field(default_factory=list)
    shell_args: List[str] = Field(default_factory=lambda: ["-NoProfile", "-ExecutionPolicy", "Bypass"])
    timeout_seconds: int = 300


class MarkdownMemoryConfig(BaseModel):
    enabled: bool = True
    auto_update: bool = True
    max_ancestor_depth: int = 5


class QdrantMemoryConfig(BaseModel):
    enabled: bool = True
    url: str = "http://localhost:6333"
    storage_path: str = "./data/qdrant"
    collection_name: str = "jarvis_memory"
    vector_size: int = 384
    distance: str = "Cosine"


class MemoryConfig(BaseModel):
    markdown: MarkdownMemoryConfig = Field(default_factory=MarkdownMemoryConfig)
    qdrant: QdrantMemoryConfig = Field(default_factory=QdrantMemoryConfig)


class TerminalConfig(BaseModel):
    max_sessions: int = 8
    session_timeout_minutes: int = 60
    buffer_limit_lines: int = 2000


class ExecutionConfig(BaseModel):
    max_retries: int = 3
    max_subagents: int = 5
    parallel_execution: bool = True


class LoggingConfig(BaseModel):
    directory: str = "./logs"
    level: str = "INFO"
    log_events_to_file: bool = True
    mask_secrets: bool = True


class PermissionCategory(BaseModel):
    policy: str = "AUTO"  # "AUTO", "ASK", "DENY"
    operations: List[str] = Field(default_factory=list)
    patterns: List[str] = Field(default_factory=list)


class PermissionsConfig(BaseModel):
    default_policy: str = "ASK"
    categories: Dict[str, PermissionCategory] = Field(default_factory=dict)


class JarvisSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Environment variables
    openai_api_key: str = Field(default="", validation_alias="OPENAI_API_KEY")
    anthropic_api_key: str = Field(default="", validation_alias="ANTHROPIC_API_KEY")
    gemini_api_key: str = Field(default="", validation_alias="GEMINI_API_KEY")
    ollama_base_url: str = Field(default="http://localhost:11434", validation_alias="OLLAMA_BASE_URL")
    tavily_api_key: str = Field(default="", validation_alias="TAVILY_API_KEY")
    serper_api_key: str = Field(default="", validation_alias="SERPER_API_KEY")
    qdrant_url: str = Field(default="http://localhost:6333", validation_alias="QDRANT_URL")
    qdrant_api_key: str = Field(default="", validation_alias="QDRANT_API_KEY")
    workspace_root: str = Field(default="E:\\", validation_alias="WORKSPACE_ROOT")
    claude_cli_path: str = Field(default="claude", validation_alias="CLAUDE_CLI_PATH")
    gemini_cli_path: str = Field(default="gemini", validation_alias="GEMINI_CLI_PATH")
    codex_cli_path: str = Field(default="codex", validation_alias="CODEX_CLI_PATH")
    jarvis_env: str = Field(default="development", validation_alias="JARVIS_ENV")
    jarvis_log_level: str = Field(default="INFO", validation_alias="JARVIS_LOG_LEVEL")

    # Loaded configurations
    workspace: WorkspaceConfig = Field(default_factory=WorkspaceConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    agents: Dict[str, AgentConfig] = Field(default_factory=dict)
    workers: Dict[str, WorkerConfig] = Field(default_factory=dict)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    terminal: TerminalConfig = Field(default_factory=TerminalConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    permissions: PermissionsConfig = Field(default_factory=PermissionsConfig)
    tools: Dict[str, List[Dict[str, Any]]] = Field(default_factory=dict)

    # Base paths
    project_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent)


_settings_instance: Optional[JarvisSettings] = None


def load_yaml_file(path: Path) -> Dict[str, Any]:
    """Safely load a YAML file."""
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            content = yaml.safe_load(f)
            return content if isinstance(content, dict) else {}
    except Exception:
        return {}


def get_config(reload: bool = False) -> JarvisSettings:
    """Get the singleton configuration instance."""
    global _settings_instance
    if _settings_instance is not None and not reload:
        return _settings_instance

    base_dir = Path(__file__).resolve().parent.parent
    config_dir = base_dir / "config"

    # Base settings from environment
    settings = JarvisSettings()
    settings.project_dir = base_dir

    # Load config.yaml
    main_cfg = load_yaml_file(config_dir / "config.yaml")
    if "workspace" in main_cfg:
        settings.workspace = WorkspaceConfig(**main_cfg["workspace"])
    if "llm" in main_cfg:
        settings.llm = LLMConfig(**main_cfg["llm"])
    if "memory" in main_cfg:
        settings.memory = MemoryConfig(**main_cfg["memory"])
    if "terminal" in main_cfg:
        settings.terminal = TerminalConfig(**main_cfg["terminal"])
    if "execution" in main_cfg:
        settings.execution = ExecutionConfig(**main_cfg["execution"])
    if "logging" in main_cfg:
        settings.logging = LoggingConfig(**main_cfg["logging"])

    # Load agents.yaml
    agents_cfg = load_yaml_file(config_dir / "agents.yaml")
    if "agents" in agents_cfg and isinstance(agents_cfg["agents"], dict):
        for k, v in agents_cfg["agents"].items():
            settings.agents[k] = AgentConfig(**v)

    # Load tools.yaml
    tools_cfg = load_yaml_file(config_dir / "tools.yaml")
    if "tools" in tools_cfg and isinstance(tools_cfg["tools"], dict):
        settings.tools = tools_cfg["tools"]

    # Load permissions.yaml
    perms_cfg = load_yaml_file(config_dir / "permissions.yaml")
    if perms_cfg:
        cats = {}
        for cat_name, cat_data in perms_cfg.get("categories", {}).items():
            cats[cat_name] = PermissionCategory(**cat_data)
        settings.permissions = PermissionsConfig(
            default_policy=perms_cfg.get("default_policy", "ASK"),
            categories=cats,
        )

    # Fallback / override workspace root from env if provided
    if settings.workspace_root and os.path.exists(settings.workspace_root):
        settings.workspace.root = settings.workspace_root

    _settings_instance = settings
    return _settings_instance
