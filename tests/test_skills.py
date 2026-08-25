"""Tests for JARVIS skills loading and selection."""

from app.skills.registry import get_skill_registry
from app.skills.selector import SkillSelector


def test_skills_loaded() -> None:
    registry = get_skill_registry(reload=True)
    skills = registry.list_skills()
    skill_names = [s.name for s in skills]

    assert "web-research" in skill_names
    assert "react" in skill_names
    assert "fastapi" in skill_names
    assert "docker" in skill_names
    assert "git-workflow" in skill_names
    assert "python-testing" in skill_names


def test_skill_selection() -> None:
    selector = SkillSelector()
    selected = selector.select_skills("Fix React component rendering performance issue", project_languages=["JavaScript"])
    names = [s.name for s in selected]

    assert "react" in names
