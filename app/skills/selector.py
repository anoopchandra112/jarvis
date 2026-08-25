"""Skill Selection Engine for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.skills.registry import SkillDefinition, get_skill_registry


class SkillSelector:
    """Selects the most relevant skills for a given task and environment."""

    def __init__(self) -> None:
        self.registry = get_skill_registry()

    def select_skills(
        self,
        task_description: str,
        project_languages: Optional[List[str]] = None,
        project_frameworks: Optional[List[str]] = None,
        explicit_skills: Optional[List[str]] = None,
    ) -> List[SkillDefinition]:
        """Select applicable skills based on criteria."""
        all_skills = self.registry.list_skills()
        selected: Dict[str, SkillDefinition] = {}

        task_lower = task_description.lower()
        langs = [l.lower() for l in (project_languages or [])]
        fws = [f.lower() for f in (project_frameworks or [])]
        explicit = [e.lower() for e in (explicit_skills or [])]

        for skill in all_skills:
            s_name = skill.name.lower()

            # 1. Explicit match
            if s_name in explicit:
                selected[skill.name] = skill
                continue

            # 2. Match skill name in task text
            if s_name in task_lower:
                selected[skill.name] = skill
                continue

            # 3. Match when_to_use phrases
            for phrase in skill.when_to_use:
                if phrase.lower() in task_lower:
                    selected[skill.name] = skill
                    break

            # 4. Match technology stack
            if s_name in langs or s_name in fws:
                selected[skill.name] = skill

        return list(selected.values())
