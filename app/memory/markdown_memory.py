"""Hierarchical memory.md management for JARVIS."""

from __future__ import annotations

import datetime
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.config import get_config


class MarkdownMemory:
    """Manages hierarchical local memory.md files across workspace folders."""

    MEMORY_TEMPLATE = """# Memory

## Purpose
{purpose}

## Projects
{projects}

## Technology
{technology}

## Important Files
{important_files}

## Architecture
{architecture}

## Commands
{commands}

## Environment
{environment}

## Known Issues
{known_issues}

## Decisions
{decisions}

## User Preferences
{user_preferences}

## Warnings
{warnings}

## Recent Work
{recent_work}

## Last Updated
{last_updated}
"""

    def __init__(self) -> None:
        self.config = get_config()

    def get_ancestor_directories(self, target_path: str, root_path: Optional[str] = None) -> List[Path]:
        r"""
        Compute ordered list of ancestor directories from root to target_path.
        Example: [E:\, E:\web, E:\web\project-a]
        """
        target = Path(target_path).resolve()
        root = Path(root_path or self.config.workspace.root).resolve()

        chain = []
        curr = target

        # Ascend up to root
        while True:
            chain.append(curr)
            if curr == root or curr.parent == curr:
                break
            # Guard against going beyond root if target is inside root
            try:
                if not curr.is_relative_to(root):
                    break
            except AttributeError:
                # Python < 3.9 compatibility (though we're on 3.12)
                pass
            curr = curr.parent

        chain.reverse()
        return chain

    def load_hierarchical_memory(
        self,
        target_path: str,
        root_path: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """
        Load all applicable memory.md files from root down to target_path.
        Returns a list of dicts: [{"path": str, "level": int, "content": str, "sections": dict}]
        """
        ancestors = self.get_ancestor_directories(target_path, root_path)
        memories: List[Dict[str, Any]] = []

        mem_name = self.config.workspace.memory_file_name

        for idx, directory in enumerate(ancestors):
            mem_file = directory / mem_name
            if mem_file.exists() and mem_file.is_file():
                try:
                    with open(mem_file, "r", encoding="utf-8", errors="replace") as f:
                        content = f.read()
                    sections = self.parse_sections(content)
                    memories.append({
                        "directory": str(directory),
                        "file_path": str(mem_file),
                        "level": idx,
                        "content": content,
                        "sections": sections,
                    })
                except Exception:
                    pass

        return memories

    def parse_sections(self, content: str) -> Dict[str, str]:
        """Parse markdown headers (## Section) into a structured dictionary."""
        sections: Dict[str, str] = {}
        pattern = r"^##\s+(.+)$"

        lines = content.splitlines()
        current_section = "General"
        section_lines: List[str] = []

        for line in lines:
            header_match = re.match(pattern, line)
            if header_match:
                if section_lines:
                    sections[current_section] = "\n".join(section_lines).strip()
                    section_lines = []
                current_section = header_match.group(1).strip()
            else:
                section_lines.append(line)

        if section_lines:
            sections[current_section] = "\n".join(section_lines).strip()

        return sections

    def update_memory_file(
        self,
        directory: str,
        updates: Dict[str, str],
    ) -> Dict[str, Any]:
        """
        Update or initialize memory.md in target directory with new/modified sections.
        """
        dir_path = Path(directory).resolve()
        dir_path.mkdir(parents=True, exist_ok=True)
        mem_file = dir_path / self.config.workspace.memory_file_name

        existing_sections: Dict[str, str] = {}
        if mem_file.exists():
            try:
                with open(mem_file, "r", encoding="utf-8", errors="replace") as f:
                    existing_sections = self.parse_sections(f.read())
            except Exception:
                pass

        # Merge updates
        for sec_name, sec_val in updates.items():
            if sec_name in existing_sections and existing_sections[sec_name]:
                # Append or update intelligently
                if sec_val not in existing_sections[sec_name]:
                    existing_sections[sec_name] = f"{existing_sections[sec_name]}\n- {sec_val}"
            else:
                existing_sections[sec_name] = sec_val

        # Update Last Updated
        now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S UTC")
        existing_sections["Last Updated"] = f"{now_str} (Automated update by JARVIS)"

        # Render template
        content = self.MEMORY_TEMPLATE.format(
            purpose=existing_sections.get("Purpose", "Autonomous project workspace."),
            projects=existing_sections.get("Projects", "Discovered projects."),
            technology=existing_sections.get("Technology", "None recorded."),
            important_files=existing_sections.get("Important Files", "None recorded."),
            architecture=existing_sections.get("Architecture", "None recorded."),
            commands=existing_sections.get("Commands", "None recorded."),
            environment=existing_sections.get("Environment", "Local development environment."),
            known_issues=existing_sections.get("Known Issues", "None."),
            decisions=existing_sections.get("Decisions", "None."),
            user_preferences=existing_sections.get("User Preferences", "Standard conventions."),
            warnings=existing_sections.get("Warnings", "Do not modify credentials automatically."),
            recent_work=existing_sections.get("Recent Work", "None."),
            last_updated=existing_sections.get("Last Updated", now_str),
        )

        try:
            with open(mem_file, "w", encoding="utf-8") as f:
                f.write(content)
            return {"file_path": str(mem_file), "success": True}
        except Exception as e:
            return {"file_path": str(mem_file), "success": False, "error": str(e)}

    def extract_durable_knowledge(
        self,
        task_summary: str,
        changes: List[str],
        commands_run: List[str],
    ) -> Dict[str, str]:
        """Extract durable items from task execution to persist into memory."""
        updates: Dict[str, str] = {}

        if task_summary:
            updates["Recent Work"] = task_summary

        if changes:
            updates["Important Files"] = "\n".join([f"- {c}" for c in changes])

        if commands_run:
            updates["Commands"] = "\n".join([f"- `{cmd}`" for cmd in commands_run])

        return updates
