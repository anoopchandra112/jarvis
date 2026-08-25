"""Project Agent for Workspace Discovery and Tech Stack Detection."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.agents.base import BaseAgent
from app.core.state import JarvisState
from app.memory.manager import get_memory_manager


class ProjectAgent(BaseAgent):
    """Scans workspace directories, identifies project boundaries, stacks, and loads memory."""

    INDICATORS = {
        "JavaScript/TypeScript": ["package.json", "tsconfig.json"],
        "React": ["package.json"],
        "Python": ["requirements.txt", "pyproject.toml", "Pipfile", "setup.py", "manage.py"],
        "FastAPI": ["requirements.txt", "pyproject.toml"],
        "Docker": ["Dockerfile", "docker-compose.yml", "compose.yaml"],
        "Rust": ["Cargo.toml"],
        "Go": ["go.mod"],
        "Java": ["pom.xml", "build.gradle"],
        "Git": [".git"],
    }

    def __init__(self) -> None:
        super().__init__(name="project", role="Workspace & Project Discovery Agent")
        self.memory_manager = get_memory_manager()

    def run(self, state: JarvisState) -> Dict[str, Any]:
        """Discover projects in working directory and load memory context."""
        task_id = state.get("task_id", "task")
        cwd = state.get("working_directory") or self.config.workspace.root

        self.logger.log_event(task_id, self.name, "project_discovery_start", {"path": cwd})

        # 1. Scan directory
        projects = self.scan_directory(cwd, max_depth=self.config.workspace.default_project_scan_depth)

        # 2. Select active project
        active_project = None
        if projects:
            active_project = projects[0]

        # 3. Load hierarchical memory
        memory_context = self.memory_manager.load_context_for_task(cwd)

        self.logger.log_event(task_id, self.name, "project_discovery_completed", {
            "projects_found": len(projects),
            "active_project": active_project.get("name") if active_project else None,
        })

        return {
            "discovered_projects": projects,
            "active_project": active_project,
            "memory_context": memory_context,
            "status": "SCANNING",
        }

    def inspect_project_at(self, path: str) -> Optional[Dict[str, Any]]:
        """Inspect a specific directory to detect tech stack and git/docker presence."""
        p = Path(path)
        if not p.exists() or not p.is_dir():
            return None

        languages = set()
        frameworks = set()
        has_git = (p / ".git").exists()
        has_docker = (p / "Dockerfile").exists() or (p / "docker-compose.yml").exists() or (p / "compose.yaml").exists()

        # Check files in root
        try:
            files_in_dir = [entry.name for entry in os.scandir(p)]
        except Exception:
            return None

        # Check indicators
        if "package.json" in files_in_dir:
            languages.add("JavaScript")
            # Inspect package.json for React/Next/Express
            try:
                with open(p / "package.json", "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read().lower()
                    if "react" in content:
                        frameworks.add("React")
                    if "next" in content:
                        frameworks.add("Next.js")
                    if "express" in content:
                        frameworks.add("Express")
                    if "typescript" in content or (p / "tsconfig.json").exists():
                        languages.add("TypeScript")
            except Exception:
                pass

        if any(f in files_in_dir for f in ["requirements.txt", "pyproject.toml", "Pipfile", "manage.py"]):
            languages.add("Python")
            try:
                for req_file in ["requirements.txt", "pyproject.toml"]:
                    if req_file in files_in_dir:
                        with open(p / req_file, "r", encoding="utf-8", errors="ignore") as f:
                            content = f.read().lower()
                            if "fastapi" in content:
                                frameworks.add("FastAPI")
                            if "django" in content:
                                frameworks.add("Django")
                            if "flask" in content:
                                frameworks.add("Flask")
            except Exception:
                pass

        if "Cargo.toml" in files_in_dir:
            languages.add("Rust")
        if "go.mod" in files_in_dir:
            languages.add("Go")

        is_project = bool(languages or frameworks or has_git or has_docker)
        if not is_project:
            return None

        return {
            "name": p.name,
            "path": str(p.resolve()),
            "languages": list(languages),
            "frameworks": list(frameworks),
            "has_git": has_git,
            "has_docker": has_docker,
        }

    def scan_directory(self, root_path: str, max_depth: int = 3) -> List[Dict[str, Any]]:
        """Recursively scan directory for software projects."""
        p = Path(root_path)
        if not p.exists() or not p.is_dir():
            return []

        projects: List[Dict[str, Any]] = []

        # Check root itself
        root_proj = self.inspect_project_at(str(p))
        if root_proj:
            projects.append(root_proj)

        # Walk subdirectories
        try:
            for item in os.scandir(p):
                if item.is_dir() and not item.name.startswith(".") and item.name not in ("node_modules", ".venv", "__pycache__", "venv"):
                    sub_proj = self.inspect_project_at(item.path)
                    if sub_proj:
                        projects.append(sub_proj)
                    elif max_depth > 1:
                        # Recurse 1 more level
                        for sub_item in os.scandir(item.path):
                            if sub_item.is_dir() and not sub_item.name.startswith("."):
                                sub_sub = self.inspect_project_at(sub_item.path)
                                if sub_sub:
                                    projects.append(sub_sub)
        except Exception:
            pass

        return projects
