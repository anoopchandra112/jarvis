"""SQLAlchemy Models for JARVIS Persistent Storage."""

from __future__ import annotations

import datetime
from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class TaskModel(Base):
    """Stores metadata and lifecycle history of tasks."""

    __tablename__ = "tasks"

    task_id = Column(String(64), primary_key=True, index=True)
    conversation_id = Column(String(64), index=True)
    user_request = Column(Text, nullable=False)
    objective = Column(Text, nullable=True)
    working_directory = Column(String(512), nullable=True)
    status = Column(String(32), default="INIT")
    final_response = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc), onupdate=lambda: datetime.datetime.now(datetime.timezone.utc))


class DiscoveredProjectModel(Base):
    """Stores discovered project metadata on user filesystem."""

    __tablename__ = "discovered_projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(256), nullable=False)
    path = Column(String(512), unique=True, index=True, nullable=False)
    languages = Column(Text, default="[]")  # JSON encoded list
    frameworks = Column(Text, default="[]")  # JSON encoded list
    has_git = Column(Boolean, default=False)
    has_docker = Column(Boolean, default=False)
    last_scanned = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))


class EventLogModel(Base):
    """Stores structured event logs."""

    __tablename__ = "event_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String(64), index=True)
    agent = Column(String(64), nullable=False)
    event = Column(String(64), nullable=False)
    tool = Column(String(64), nullable=True)
    duration_ms = Column(Integer, nullable=True)
    details = Column(Text, default="{}")
    error = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.datetime.now(datetime.timezone.utc))
