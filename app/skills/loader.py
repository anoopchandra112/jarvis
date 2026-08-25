"""Skill Loader for parsing SKILL.md files."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
import yaml
from app.config import get_config
from app.skills.registry import SkillDefinition, SkillRegistry


class SkillLoader:
    """Discovers and parses SKILL.md files into typed SkillDefinitions."""

    def __init__(self, skills_dir: Optional[Path] = None) -> None:
        self.config = get_config()
        self.skills_dir = skills_dir or (self.config.project_dir / "skills")

    def load_all_skills(self, registry: SkillRegistry) -> int:
        """Scan skills folder and load all SKILL.md packages into registry."""
        if not self.skills_dir.exists():
            return 0

        loaded_count = 0
        for item in os.scandir(self.skills_dir):
            if item.is_dir():
                skill_file = Path(item.path) / "SKILL.md"
                if skill_file.exists():
                    skill = self.parse_skill_file(skill_file)
                    if skill:
                        registry.register(skill)
                        loaded_count += 1

        return loaded_count

    def parse_skill_file(self, file_path: Path) -> Optional[SkillDefinition]:
        """Parse a single SKILL.md file with YAML frontmatter."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                content = f.read()

            frontmatter: Dict[str, Any] = {}
            body = content

            # Match frontmatter between --- and ---
            match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", content, re.DOTALL)
            if match:
                fm_raw = match.group(1)
                body = match.group(2).strip()
                try:
                    loaded_yaml = yaml.safe_load(fm_raw)
                    if isinstance(loaded_yaml, dict):
                        frontmatter = loaded_yaml
                except Exception:
                    pass

            name = frontmatter.get("name") or file_path.parent.name
            purpose = frontmatter.get("purpose") or frontmatter.get("description") or "Skill instructions."
            raw_wtu = frontmatter.get("when_to_use") or []
            when_to_use = [str(x) for x in (raw_wtu if isinstance(raw_wtu, list) else [raw_wtu])]
            raw_tr = frontmatter.get("tools_required") or frontmatter.get("tools") or []
            tools_required = [str(x) for x in (raw_tr if isinstance(raw_tr, list) else [raw_tr])]
            raw_c = frontmatter.get("constraints") or []
            constraints = [str(x) if isinstance(x, str) else yaml.dump(x).strip() for x in (raw_c if isinstance(raw_c, list) else [raw_c])]

            return SkillDefinition(
                name=str(name),
                purpose=str(purpose),
                when_to_use=when_to_use,
                tools_required=tools_required,
                instructions=body,
                constraints=constraints,
                expected_output=str(frontmatter.get("expected_output", "")),
                file_path=str(file_path.resolve()),
            )
        except Exception:
            return None
