"""Tests for JARVIS hierarchical and semantic memory systems."""

import tempfile
from pathlib import Path
from app.memory.markdown_memory import MarkdownMemory
from app.memory.qdrant import QdrantMemory


def test_markdown_memory_hierarchy() -> None:
    mem = MarkdownMemory()
    with tempfile.TemporaryDirectory() as tmpdir:
        root = Path(tmpdir)
        sub1 = root / "web"
        sub2 = sub1 / "project-a"
        sub2.mkdir(parents=True)

        # Create root memory.md
        (root / "memory.md").write_text("# Memory\n\n## Purpose\nRoot workspace for testing.\n", encoding="utf-8")
        # Create sub2 memory.md
        (sub2 / "memory.md").write_text("# Memory\n\n## Technology\n- Python 3.12\n- FastAPI\n", encoding="utf-8")

        loaded = mem.load_hierarchical_memory(str(sub2), root_path=str(root))
        assert len(loaded) == 2
        assert loaded[0]["sections"].get("Purpose") == "Root workspace for testing."
        assert "FastAPI" in loaded[1]["sections"].get("Technology", "")


def test_markdown_memory_update() -> None:
    mem = MarkdownMemory()
    with tempfile.TemporaryDirectory() as tmpdir:
        dir_path = Path(tmpdir) / "test_proj"
        res = mem.update_memory_file(str(dir_path), {
            "Purpose": "Testing update capability",
            "Commands": "pytest -v",
        })
        assert res["success"] is True

        # Read back
        mem_file = dir_path / "memory.md"
        assert mem_file.exists()
        content = mem_file.read_text(encoding="utf-8")
        assert "Testing update capability" in content
        assert "pytest -v" in content
        assert "## Last Updated" in content


def test_qdrant_semantic_memory() -> None:
    qdrant = QdrantMemory()
    stored = qdrant.store_memory(
        memory_id="mem_test_1",
        text="Docker Compose stack uses port 8000 for backend and PostgreSQL on port 5432.",
        metadata={"project": "test-app"},
    )
    assert stored is True

    hits = qdrant.search("What port is PostgreSQL on?", limit=2)
    assert len(hits) > 0
    assert "PostgreSQL" in hits[0]["text"]
