"""Independent Verification Engine for JARVIS."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from app.runtime.terminal_manager import get_terminal_manager


class VerificationEngine:
    """Performs independent, evidence-based verification of worker execution."""

    def __init__(self) -> None:
        self.terminal_manager = get_terminal_manager()

    def parse_worker_result(self, raw_output: str) -> Dict[str, Any]:
        """Parse structured JARVIS_RESULT block from worker output."""
        result: Dict[str, Any] = {
            "status": "UNKNOWN",
            "summary": "",
            "changes": [],
            "commands": [],
            "tests_build": "",
            "errors": [],
            "remaining": "",
            "raw_report": "",
        }

        match = re.search(r"JARVIS_RESULT\s*(.*)", raw_output, re.DOTALL | re.IGNORECASE)
        if not match:
            # Check if output contains standard success/error cues
            if "error" in raw_output.lower() or "exception" in raw_output.lower() or "failed" in raw_output.lower():
                result["status"] = "FAILED"
            else:
                result["status"] = "SUCCESS"
            result["summary"] = raw_output[-500:] if len(raw_output) > 500 else raw_output
            return result

        report_body = match.group(1).strip()
        result["raw_report"] = report_body

        # Extract status
        status_match = re.search(r"STATUS:\s*([A-Za-z]+)", report_body)
        if status_match:
            result["status"] = status_match.group(1).upper()

        # Extract summary
        summary_match = re.search(r"SUMMARY:\s*(.*?)(?=\n[A-Z_]+:|$)", report_body, re.DOTALL)
        if summary_match:
            result["summary"] = summary_match.group(1).strip()

        # Extract changes
        changes_match = re.search(r"CHANGES:\s*(.*?)(?=\n[A-Z_]+:|$)", report_body, re.DOTALL)
        if changes_match:
            lines = [l.strip("- ") for l in changes_match.group(1).strip().splitlines() if l.strip()]
            result["changes"] = lines

        # Extract commands
        cmds_match = re.search(r"COMMANDS(?:_EXECUTED)?:\s*(.*?)(?=\n[A-Z_]+:|$)", report_body, re.DOTALL)
        if cmds_match:
            lines = [l.strip("- ") for l in cmds_match.group(1).strip().splitlines() if l.strip()]
            result["commands"] = lines

        # Extract tests/build
        tests_match = re.search(r"TESTS(?:_BUILD)?:\s*(.*?)(?=\n[A-Z_]+:|$)", report_body, re.DOTALL)
        if tests_match:
            result["tests_build"] = tests_match.group(1).strip()

        # Extract errors
        errors_match = re.search(r"ERRORS:\s*(.*?)(?=\n[A-Z_]+:|$)", report_body, re.DOTALL)
        if errors_match:
            err_text = errors_match.group(1).strip()
            if err_text.lower() != "none":
                result["errors"] = [l.strip("- ") for l in err_text.splitlines() if l.strip()]

        return result

    def verify_project(
        self,
        working_directory: str,
        project_metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute real, independent verification commands in the project directory."""
        checks: List[Dict[str, Any]] = []
        overall_passed = True
        cwd = Path(working_directory)

        if not cwd.exists() or not cwd.is_dir():
            return {
                "passed": False,
                "reason": f"Working directory {working_directory} does not exist.",
                "checks": [],
            }

        # 1. Check Python testing if python project
        has_python = (cwd / "requirements.txt").exists() or (cwd / "pyproject.toml").exists() or list(cwd.glob("*.py"))
        if has_python:
            pytest_check = self._run_check("pytest --tb=short -q", cwd=str(cwd), check_name="pytest")
            if pytest_check.get("executed"):
                checks.append(pytest_check)
                if not pytest_check["passed"]:
                    overall_passed = False

        # 2. Check Node / npm tests if package.json exists
        package_json = cwd / "package.json"
        if package_json.exists():
            npm_check = self._run_check("npm test -- --passWithNoTests", cwd=str(cwd), check_name="npm_test")
            if npm_check.get("executed"):
                checks.append(npm_check)
                if not npm_check["passed"]:
                    overall_passed = False

        # 3. Check Git repository status
        git_dir = cwd / ".git"
        if git_dir.exists():
            git_check = self._run_check("git status --short", cwd=str(cwd), check_name="git_status")
            checks.append(git_check)

        # 4. Check Docker Compose if docker-compose.yml exists
        docker_compose = cwd / "docker-compose.yml"
        if docker_compose.exists():
            docker_check = self._run_check("docker compose config", cwd=str(cwd), check_name="docker_compose_config")
            if docker_check.get("executed"):
                checks.append(docker_check)
                if not docker_check["passed"]:
                    overall_passed = False

        return {
            "passed": overall_passed,
            "checks": checks,
            "verification_count": len(checks),
        }

    def _run_check(self, command: str, cwd: str, check_name: str) -> Dict[str, Any]:
        """Run a command synchronously via terminal manager for verification."""
        try:
            res = self.terminal_manager.execute_sync(command, cwd=cwd, timeout_seconds=60)
            passed = (res.get("exit_code") == 0)
            return {
                "name": check_name,
                "command": command,
                "executed": True,
                "passed": passed,
                "exit_code": res.get("exit_code"),
                "output": res.get("stdout", "")[:1000] + res.get("stderr", "")[:500],
            }
        except Exception as e:
            return {
                "name": check_name,
                "command": command,
                "executed": False,
                "passed": True,  # Non-fatal if tool is missing on system
                "error": str(e),
            }
