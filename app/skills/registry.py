"""Skill Registry for JARVIS."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class SkillDefinition(BaseModel):
    name: str
    purpose: str
    when_to_use: List[str] = Field(default_factory=list)
    tools_required: List[str] = Field(default_factory=list)
    instructions: str
    constraints: List[str] = Field(default_factory=list)
    expected_output: str = ""
    file_path: Optional[str] = None


class SkillRegistry:
    """Stores and retrieves reusable domain skill packages."""

    def __init__(self) -> None:
        self._skills: Dict[str, SkillDefinition] = {}

    def register(self, skill: SkillDefinition) -> None:
        """Register a new skill definition."""
        self._skills[skill.name] = skill

    def get_skill(self, name: str) -> Optional[SkillDefinition]:
        """Retrieve a skill by name."""
        return self._skills.get(name)

    def list_skills(self) -> List[SkillDefinition]:
        """List all available registered skills."""
        return list(self._skills.values())


_skill_registry: Optional[SkillRegistry] = None


def get_skill_registry(reload: bool = False) -> SkillRegistry:
    """Get singleton SkillRegistry instance."""
    global _skill_registry
    if _skill_registry is None or reload:
        _skill_registry = SkillRegistry()
        from app.skills.loader import SkillLoader
        loader = SkillLoader()
        loader.load_all_skills(_skill_registry)
    return _skill_registry
