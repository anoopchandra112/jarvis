"""Tests for project detection and tech stack inspection."""

import json
import tempfile
from pathlib import Path
from app.agents.project import ProjectAgent


def test_detect_react_project() -> None:
    agent = ProjectAgent()
    with tempfile.TemporaryDirectory() as tmpdir:
        proj_dir = Path(tmpdir) / "my-react-app"
        proj_dir.mkdir()
        (proj_dir / "package.json").write_text(json.dumps({
            "name": "my-react-app",
            "dependencies": {"react": "^18.2.0", "react-dom": "^18.2.0"}
        }), encoding="utf-8")

        detected = agent.inspect_project_at(str(proj_dir))
        assert detected is not None
        assert detected["name"] == "my-react-app"
        assert "JavaScript" in detected["languages"]
        assert "React" in detected["frameworks"]


def test_detect_fastapi_docker_project() -> None:
    agent = ProjectAgent()
    with tempfile.TemporaryDirectory() as tmpdir:
        proj_dir = Path(tmpdir) / "my-api"
        proj_dir.mkdir()
        (proj_dir / "requirements.txt").write_text("fastapi>=0.110.0\nuvicorn\n", encoding="utf-8")
        (proj_dir / "Dockerfile").write_text("FROM python:3.12-slim\n", encoding="utf-8")

        detected = agent.inspect_project_at(str(proj_dir))
        assert detected is not None
        assert "Python" in detected["languages"]
        assert "FastAPI" in detected["frameworks"]
        assert detected["has_docker"] is True
