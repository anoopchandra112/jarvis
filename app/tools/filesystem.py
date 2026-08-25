"""Filesystem and Code Search Tools for JARVIS."""

from __future__ import annotations

import fnmatch
import os
import re
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.config import get_config


def list_directory(path: str, max_depth: int = 2) -> Dict[str, Any]:
    """List files and subdirectories with sizes and types."""
    p = Path(path)
    if not p.exists():
        return {"error": f"Path '{path}' does not exist."}
    if not p.is_dir():
        return {"error": f"Path '{path}' is a file, not a directory."}

    items = []
    try:
        for entry in os.scandir(p):
            is_dir = entry.is_dir()
            size = 0 if is_dir else entry.stat().st_size
            items.append({
                "name": entry.name,
                "path": entry.path,
                "is_dir": is_dir,
                "size_bytes": size,
            })
    except Exception as e:
        return {"error": str(e)}

    # Sort directories first, then filenames
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    return {"path": str(p.resolve()), "items": items, "count": len(items)}


def read_file(path: str, start_line: Optional[int] = None, end_line: Optional[int] = None) -> Dict[str, Any]:
    """Read full or sliced content of a text file."""
    p = Path(path)
    if not p.exists():
        return {"error": f"File '{path}' does not exist."}
    if not p.is_file():
        return {"error": f"Path '{path}' is a directory, not a file."}

    try:
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()

        total_lines = len(lines)
        s = max(1, start_line or 1) - 1
        e = min(total_lines, end_line or total_lines)

        content = "".join(lines[s:e])
        return {
            "path": str(p.resolve()),
            "content": content,
            "total_lines": total_lines,
            "start_line": s + 1,
            "end_line": e,
        }
    except Exception as e:
        return {"error": str(e)}


def write_file(path: str, content: str, overwrite: bool = True) -> Dict[str, Any]:
    """Create or overwrite a file with given content."""
    p = Path(path)
    if p.exists() and not overwrite:
        return {"error": f"File '{path}' already exists and overwrite is False."}

    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(content)
        return {"path": str(p.resolve()), "bytes_written": len(content.encode("utf-8")), "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}


def edit_file(path: str, old_content: str, new_content: str) -> Dict[str, Any]:
    """Apply targeted replacement in a file."""
    p = Path(path)
    if not p.exists() or not p.is_file():
        return {"error": f"File '{path}' does not exist or is not a file."}

    try:
        with open(p, "r", encoding="utf-8") as f:
            text = f.read()

        if old_content not in text:
            return {"error": "Target content to replace was not found in file.", "success": False}

        updated = text.replace(old_content, new_content, 1)
        with open(p, "w", encoding="utf-8") as f:
            f.write(updated)

        return {"path": str(p.resolve()), "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}


def delete_file(path: str) -> Dict[str, Any]:
    """Delete a file from the filesystem."""
    p = Path(path)
    if not p.exists():
        return {"error": f"Path '{path}' does not exist."}

    try:
        if p.is_file():
            p.unlink()
        elif p.is_dir():
            shutil.rmtree(p)
        return {"path": str(p.resolve()), "deleted": True, "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}


def move_file(source: str, destination: str) -> Dict[str, Any]:
    """Move or rename a file or directory."""
    src = Path(source)
    dst = Path(destination)
    if not src.exists():
        return {"error": f"Source '{source}' does not exist."}

    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
        return {"source": str(src), "destination": str(dst), "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}


def copy_file(source: str, destination: str) -> Dict[str, Any]:
    """Copy a file or directory."""
    src = Path(source)
    dst = Path(destination)
    if not src.exists():
        return {"error": f"Source '{source}' does not exist."}

    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(str(src), str(dst), dirs_exist_ok=True)
        else:
            shutil.copy2(str(src), str(dst))
        return {"source": str(src), "destination": str(dst), "success": True}
    except Exception as e:
        return {"error": str(e), "success": False}


def search_files(path: str, pattern: str = "*", max_results: int = 50) -> Dict[str, Any]:
    """Search for files matching glob pattern."""
    p = Path(path)
    if not p.exists():
        return {"error": f"Path '{path}' does not exist."}

    results = []
    try:
        for root, dirs, files in os.walk(p):
            # Ignore hidden and virtual env / node_modules dirs
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", ".venv", "__pycache__", "venv")]
            for filename in files:
                if fnmatch.fnmatch(filename, pattern):
                    full_path = os.path.join(root, filename)
                    results.append(full_path)
                    if len(results) >= max_results:
                        break
            if len(results) >= max_results:
                break
        return {"path": str(p.resolve()), "pattern": pattern, "matches": results, "count": len(results)}
    except Exception as e:
        return {"error": str(e)}


def search_code(path: str, query: str, is_regex: bool = False, max_results: int = 50) -> Dict[str, Any]:
    """Search for text or regex pattern across source code files."""
    p = Path(path)
    if not p.exists():
        return {"error": f"Path '{path}' does not exist."}

    matches = []
    pattern = re.compile(query, re.IGNORECASE) if is_regex else None

    try:
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if not d.startswith(".") and d not in ("node_modules", ".venv", "__pycache__", "venv", ".git")]
            for filename in files:
                ext = os.path.splitext(filename)[1].lower()
                if ext in (".py", ".js", ".jsx", ".ts", ".tsx", ".html", ".css", ".json", ".md", ".yaml", ".yml", ".go", ".rs", ".java", ".c", ".cpp"):
                    filepath = os.path.join(root, filename)
                    try:
                        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                            for idx, line in enumerate(f, 1):
                                match_found = pattern.search(line) if pattern else (query.lower() in line.lower())
                                if match_found:
                                    matches.append({
                                        "file": filepath,
                                        "line_number": idx,
                                        "line_content": line.strip(),
                                    })
                                    if len(matches) >= max_results:
                                        break
                    except Exception:
                        pass
                if len(matches) >= max_results:
                    break
            if len(matches) >= max_results:
                break

        return {"path": str(p.resolve()), "query": query, "matches": matches, "count": len(matches)}
    except Exception as e:
        return {"error": str(e)}


def register_filesystem_tools(registry: Any) -> None:
    """Register all filesystem tools with the registry."""
    registry.register("list_directory", list_directory, "List files and subdirectories in a directory path.", category="filesystem")
    registry.register("read_file", read_file, "Read content of a file.", category="filesystem")
    registry.register("write_file", write_file, "Create or overwrite a file with given content.", category="filesystem")
    registry.register("edit_file", edit_file, "Apply targeted replacement to a file.", category="filesystem")
    registry.register("delete_file", delete_file, "Delete a file or folder.", category="filesystem")
    registry.register("move_file", move_file, "Move or rename a file or folder.", category="filesystem")
    registry.register("copy_file", copy_file, "Copy a file or directory.", category="filesystem")
    registry.register("search_files", search_files, "Search for files by pattern.", category="filesystem")
    registry.register("search_code", search_code, "Search for code patterns across files.", category="code")
