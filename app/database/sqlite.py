"""SQLite Database Manager for JARVIS."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import get_config
from app.database.models import Base, DiscoveredProjectModel, EventLogModel, TaskModel


class DatabaseManager:
    """Manages SQLite database schema and persistence."""

    def __init__(self, db_path: Optional[str] = None) -> None:
        self.config = get_config()
        base_dir = self.config.project_dir
        path_str = db_path or str((base_dir / "data" / "jarvis.db").resolve())

        # Ensure directory exists
        Path(path_str).parent.mkdir(parents=True, exist_ok=True)

        self.engine = create_engine(f"sqlite:///{path_str}", echo=False)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self._init_db()

    def _init_db(self) -> None:
        """Create tables if they don't exist."""
        Base.metadata.create_all(bind=self.engine)

    def save_task(
        self,
        task_id: str,
        conversation_id: str,
        user_request: str,
        objective: Optional[str] = None,
        working_directory: Optional[str] = None,
        status: str = "INIT",
        final_response: Optional[str] = None,
        retry_count: int = 0,
    ) -> None:
        """Save or update task metadata."""
        with self.SessionLocal() as session:
            task = session.query(TaskModel).filter(TaskModel.task_id == task_id).first()
            if not task:
                task = TaskModel(
                    task_id=task_id,
                    conversation_id=conversation_id,
                    user_request=user_request,
                    objective=objective,
                    working_directory=working_directory,
                    status=status,
                    final_response=final_response,
                    retry_count=retry_count,
                )
                session.add(task)
            else:
                task.status = status
                task.objective = objective or task.objective
                task.final_response = final_response or task.final_response
                task.retry_count = retry_count
            session.commit()

    def record_project(self, project: Dict[str, Any]) -> None:
        """Record or update discovered project metadata."""
        path = project.get("path", "")
        if not path:
            return

        with self.SessionLocal() as session:
            proj = session.query(DiscoveredProjectModel).filter(DiscoveredProjectModel.path == path).first()
            if not proj:
                proj = DiscoveredProjectModel(
                    name=project.get("name", "Unnamed"),
                    path=path,
                    languages=json.dumps(project.get("languages", [])),
                    frameworks=json.dumps(project.get("frameworks", [])),
                    has_git=project.get("has_git", False),
                    has_docker=project.get("has_docker", False),
                )
                session.add(proj)
            else:
                proj.name = project.get("name", proj.name)
                proj.languages = json.dumps(project.get("languages", []))
                proj.frameworks = json.dumps(project.get("frameworks", []))
                proj.has_git = project.get("has_git", False)
                proj.has_docker = project.get("has_docker", False)
            session.commit()

    def list_recent_tasks(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieve most recent tasks."""
        with self.SessionLocal() as session:
            tasks = session.query(TaskModel).order_by(TaskModel.created_at.desc()).limit(limit).all()
            return [
                {
                    "task_id": t.task_id,
                    "user_request": t.user_request,
                    "objective": t.objective,
                    "status": t.status,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
                for t in tasks
            ]


_db_manager: Optional[DatabaseManager] = None


def get_db_manager() -> DatabaseManager:
    """Get singleton DatabaseManager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager
