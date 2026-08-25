"""Task Planning Engine for JARVIS."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional
from app.config import get_config
from app.core.state import JarvisState


class TaskPlanner:
    """Intelligent Planner for decomposing user requests into actionable agent steps."""

    def __init__(self) -> None:
        self.config = get_config()

    def create_plan(self, state: JarvisState) -> Dict[str, Any]:
        """Analyze request and generate structured execution plan with multi-turn context."""
        user_request = state.get("user_request", "")
        working_directory = state.get("working_directory") or self.config.workspace.root
        discovered_projects = state.get("discovered_projects", [])
        memory_context = state.get("memory_context", [])
        messages = state.get("messages", [])

        # Enrich contextual directives (e.g. "ok do implement this", "build that feature")
        effective_request = user_request
        if any(w in user_request.lower() for w in ["this", "that", "it", "proceed", "go ahead"]) and messages:
            last_assistant_msg = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "assistant"), "")
            if last_assistant_msg:
                effective_request = f"{user_request} (Context from prior discussion: {last_assistant_msg[:200]})"

        # 1. Non-engineering conversational/general reasoning routes directly to J.A.R.V.I.S. Persona
        if not self._is_workspace_engineering_task(user_request, messages):
            return {
                "objective": user_request,
                "reasoning": "Conversational / General AI Directive — routing to J.A.R.V.I.S. Iron Man Persona via active LLM / AGY.",
                "needs_research": False,
                "needs_project_discovery": False,
                "needs_coding": False,
                "needs_computer": False,
                "needs_verification": False,
                "is_conversational": True,
                "relevant_skills": [],
                "target_path": working_directory,
                "plan": [
                    {
                        "step_id": 1,
                        "title": "J.A.R.V.I.S. Persona Response",
                        "description": f"Generate dynamic J.A.R.V.I.S. Iron Man response to: '{user_request}'.",
                        "assigned_agent": "supervisor",
                        "status": "pending",
                    }
                ],
            }

        # 2. Actionable Engineering Tasks decomposed via LLM or Heuristics
        llm = self._get_llm()
        if llm:
            try:
                return self._plan_with_llm(llm, effective_request, working_directory, memory_context, discovered_projects)
            except Exception as e:
                # Fallback to rule-based planner if LLM call fails
                return self._plan_heuristically(effective_request, working_directory, error_fallback=str(e))

        return self._plan_heuristically(effective_request, working_directory)

    def _is_workspace_engineering_task(self, user_request: str, messages: Optional[List[Dict[str, Any]]] = None) -> bool:
        """Classify whether user input is a direct execution order vs consultative inquiry/conversation."""
        req_clean = user_request.strip().lower()

        # Check if this is a consultative / architectural question (e.g. "what feature we can implement", "what do you suggest")
        consultation_patterns = [
            "what feature", "what features", "what can we", "what should we", "what do you suggest",
            "what do you recommend", "suggest features", "how can we improve", "what can be implemented",
            "give me ideas", "what are the options", "what would you recommend", "which feature",
            "how to implement", "how would you implement", "what is your opinion",
        ]
        is_consultation = any(p in req_clean for p in consultation_patterns)
        if is_consultation:
            # Consultative questions should be answered thoughtfully by J.A.R.V.I.S., not blindly executed as code
            return False

        coding_verbs = [
            "implement", "implment", "build", "buid", "refactor", "patch", "write code", "create project",
            "create file", "add feature", "update code", "modify code", "delete file",
            "install", "setup", "deploy", "migrate", "optimize code", "debug",
        ]
        inspection_verbs = [
            "scan directory", "scan workspace", "list files", "list projects", "find files",
            "inspect project", "inspect workspace", "show files", "check git", "git status",
            "git diff", "git log", "git commit", "git push", "docker ps", "docker compose",
        ]
        testing_verbs = [
            "run tests", "pytest", "npm test", "cargo test", "run test", "lint", "typecheck",
        ]
        research_verbs = [
            "research documentation", "web search for", "look up documentation for", "search web for",
        ]

        system_verbs = [
            "run the app", "run app", "start server", "start the app", "launch server", "launch app",
            "open port", "restart server", "restart service", "check port", "hit on this", "check in browser",
            "open 5001", "port 5001", "playwright", "health check", "http://", "https://", "localhost",
        ]

        has_path = bool(re.search(r'([A-Za-z]:\\[^\s"]+|\.py|\.ts|\.tsx|\.json|\.md|Dockerfile|package\.json)', user_request))
        is_coding = any(v in req_clean for v in coding_verbs)
        is_inspection = any(v in req_clean for v in inspection_verbs)
        is_testing = any(v in req_clean for v in testing_verbs)
        is_research = any(v in req_clean for v in research_verbs)
        is_system = any(v in req_clean for v in system_verbs)

        # Check if user says "do this", "build this", "implement this" following a previous technical suggestion
        contextual_action = False
        if any(p in req_clean for p in ["do this", "implement this", "implment this", "build this", "apply this", "let's do it", "go ahead and build", "execute this"]):
            contextual_action = True

        return bool(is_coding or is_inspection or is_testing or is_research or is_system or contextual_action or (has_path and any(w in req_clean for w in ["scan", "list", "find", "check", "inspect", "open", "run"])))

    def replan(self, state: JarvisState, failure_reason: str) -> Dict[str, Any]:
        """Generate a repair/replan strategy when an execution or verification step fails."""
        user_request = state.get("user_request", "")
        objective = state.get("objective", "")
        plan = state.get("plan", [])
        retry_count = state.get("retry_count", 0)

        llm = self._get_llm()
        if llm and retry_count < self.config.execution.max_retries:
            try:
                prompt = f"""
You are the JARVIS Autonomous Re-planning Engine.
Original User Request: {user_request}
Current Objective: {objective}
Existing Plan: {json.dumps(plan, indent=2)}
Failure Reason / Observation: {failure_reason}
Retry Attempt: {retry_count + 1} of {self.config.execution.max_retries}

Provide an adjusted JSON response:
{{
  "objective": "{objective}",
  "reasoning": "Explanation of adjustment",
  "needs_research": false,
  "needs_coding": true,
  "needs_verification": true,
  "plan": [
    {{
      "step_id": 1,
      "title": "Repair action",
      "description": "Specific repair instructions targeting the failure",
      "assigned_agent": "coding"
    }}
  ]
}}
Respond with ONLY valid JSON.
"""
                response = llm.invoke(prompt)
                content = response.content if hasattr(response, "content") else str(response)
                parsed = self._extract_json(content)
                if parsed and "plan" in parsed:
                    return parsed
            except Exception:
                pass

        # Fallback repair plan
        return {
            "objective": f"Repair: {objective}",
            "reasoning": f"Addressing failure: {failure_reason}",
            "needs_research": False,
            "needs_coding": True,
            "needs_verification": True,
            "plan": [
                {
                    "step_id": 1,
                    "title": "Diagnose and repair issue",
                    "description": f"Fix root cause of failure: {failure_reason}. Inspect logs and apply verified patch.",
                    "assigned_agent": "coding",
                    "status": "pending",
                },
                {
                    "step_id": 2,
                    "title": "Re-verify solution",
                    "description": "Execute project test suite and verify build integrity.",
                    "assigned_agent": "reviewer",
                    "status": "pending",
                },
            ],
        }

    def _get_llm(self) -> Any:
        """Instantiate configured LLM provider or active AGY CLI."""
        from app.core.llm import get_active_llm
        return get_active_llm()

    def _plan_with_llm(
        self,
        llm: Any,
        user_request: str,
        working_directory: str,
        memory_context: List[Dict[str, Any]],
        discovered_projects: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Construct prompt and invoke LLM for plan generation."""
        prompt = f"""
You are the JARVIS Autonomous Computer Agent Supervisor and Planner.
Analyze the user request and determine the exact plan, agents needed, and execution strategy.

User Request: {user_request}
Working Directory: {working_directory}
Projects Discovered: {json.dumps(discovered_projects, indent=2)}
Memory Context: {json.dumps(memory_context, indent=2)}

Available Agents:
- "project": Codebase inspection, directory scanning, stack identification, memory loading.
- "research": Web search, documentation fetching, technology best practice synthesis.
- "coding": Integrated terminal code modifications, patch application, dependencies.
- "computer": OS operations, system diagnostics, browser automation.
- "reviewer": Running tests, build checks, git diff analysis, independent verification.

Return JSON adhering strictly to this format:
{{
  "objective": "Clear concise objective statement",
  "reasoning": "Why this plan is optimal",
  "needs_research": true/false,
  "needs_project_discovery": true/false,
  "needs_coding": true/false,
  "needs_computer": true/false,
  "needs_verification": true/false,
  "relevant_skills": ["web-research", "react", "fastapi", "docker", "git-workflow", "python-testing"],
  "target_path": "{working_directory}",
  "plan": [
    {{
      "step_id": 1,
      "title": "Step summary",
      "description": "Detailed actionable instruction",
      "assigned_agent": "project/research/coding/computer/reviewer"
    }}
  ]
}}
Respond with ONLY valid JSON.
"""
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
        parsed = self._extract_json(content)
        if parsed and "plan" in parsed and "objective" in parsed:
            return parsed

        return self._plan_heuristically(user_request, working_directory)

    def _plan_heuristically(
        self,
        user_request: str,
        working_directory: str,
        error_fallback: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Classify between Conversational/Persona Queries and Actionable Workspace Engineering Tasks."""
        req_clean = user_request.strip().lower()

        # Actionable engineering verbs and patterns
        coding_verbs = [
            "implement", "fix", "build", "refactor", "patch", "write code", "create project",
            "create file", "add feature", "update code", "modify code", "delete file",
            "install", "setup", "deploy", "migrate", "optimize code", "debug",
        ]
        inspection_verbs = [
            "scan directory", "scan workspace", "list files", "list projects", "find files",
            "inspect project", "inspect workspace", "show files", "check git", "git status",
            "git diff", "git log", "git commit", "git push", "docker ps", "docker compose",
        ]
        testing_verbs = [
            "run tests", "pytest", "npm test", "cargo test", "run test", "lint", "typecheck",
        ]
        research_verbs = [
            "research documentation", "web search for", "look up documentation for", "search web for",
        ]

        has_path = bool(re.search(r'([A-Za-z]:\\[^\s"]+|\.py|\.ts|\.tsx|\.json|\.md|Dockerfile|package\.json)', user_request))
        is_coding = any(v in req_clean for v in coding_verbs)
        is_inspection = any(v in req_clean for v in inspection_verbs)
        is_testing = any(v in req_clean for v in testing_verbs)
        is_research = any(v in req_clean for v in research_verbs)

        is_workspace_task = is_coding or is_inspection or is_testing or is_research or (has_path and any(w in req_clean for w in ["scan", "list", "find", "check", "inspect", "open", "run"]))

        # If it's NOT an explicit codebase engineering task, it's Conversational / General AI Reasoning
        if not is_workspace_task:
            return {
                "objective": user_request,
                "reasoning": "Conversational / General Reasoning — invoking J.A.R.V.I.S. Iron Man Persona via active LLM / AGY.",
                "needs_research": False,
                "needs_project_discovery": False,
                "needs_coding": False,
                "needs_computer": False,
                "needs_verification": False,
                "is_conversational": True,
                "relevant_skills": [],
                "target_path": working_directory,
                "plan": [
                    {
                        "step_id": 1,
                        "title": "J.A.R.V.I.S. Conversational Response",
                        "description": f"Generate authentic J.A.R.V.I.S. Iron Man response to: '{user_request}'.",
                        "assigned_agent": "supervisor",
                        "status": "pending",
                    }
                ],
            }

        # Operational task intent classification
        is_research = any(w in req_clean for w in ["research", "search", "lookup", "how to", "latest", "what is", "best way"])
        is_coding = any(w in req_clean for w in ["fix", "implement", "build", "create", "refactor", "update", "add", "modify", "write", "patch", "optimize"])
        is_inspection = any(w in req_clean for w in ["list", "find", "show", "inspect", "check", "scan", "where is", "projects"])
        is_testing = any(w in req_clean for w in ["test", "verify", "lint", "check build", "run tests"])
        is_network = any(w in req_clean for w in ["http://", "https://", "port", "hit on this", "in browser", "check it before", "playwright", "health check", "probe", "server online", "can not see", "localhost"])

        steps = []
        step_id = 1
        skills = []

        # Target directory extraction if specified (e.g. E:\web or /path)
        path_match = re.search(r'([A-Za-z]:\\[^\s"]+)', user_request)
        target_path = path_match.group(1) if path_match else working_directory

        # Skill selection
        if "react" in req_clean or "frontend" in req_clean:
            skills.append("react")
        if "fastapi" in req_clean or "api" in req_clean or "backend" in req_clean:
            skills.append("fastapi")
        if "docker" in req_clean or "container" in req_clean or "compose" in req_clean:
            skills.append("docker")
        if "test" in req_clean or "pytest" in req_clean:
            skills.append("python-testing")
        if "git" in req_clean:
            skills.append("git-workflow")
        if is_research:
            skills.append("web-research")

        # Step 1: Context & Project Discovery
        if is_coding or is_inspection or not is_network:
            steps.append({
                "step_id": step_id,
                "title": "Project Discovery & Tech Stack Detection",
                "description": f"Scan directory '{target_path}' and detect tech stack, git status, and dependencies.",
                "assigned_agent": "project",
                "status": "pending",
            })
            step_id += 1

        # Step 2: Research if technical uncertainty exists
        if is_research:
            steps.append({
                "step_id": step_id,
                "title": "Technical Documentation Research",
                "description": f"Research official documentation and best practices for: '{user_request}'.",
                "assigned_agent": "research",
                "status": "pending",
            })
            step_id += 1

        # Step 3: Network Probe & Playwright Browser Verification
        if is_network:
            steps.append({
                "step_id": step_id,
                "title": "Network Probe & Browser Verification",
                "description": f"Perform real TCP socket check, HTTP health probe, and Playwright verification for: '{user_request}'.",
                "assigned_agent": "computer",
                "status": "pending",
            })
            step_id += 1

        # Step 4: Code Implementation
        if is_coding:
            steps.append({
                "step_id": step_id,
                "title": "Code Implementation",
                "description": f"Execute code modifications according to objective: '{user_request}'.",
                "assigned_agent": "coding",
                "status": "pending",
            })
            step_id += 1

        # Step 5: Verification & Testing
        if is_coding or is_testing:
            steps.append({
                "step_id": step_id,
                "title": "Independent Verification",
                "description": f"Run automated test suites and linting checks to verify changes for: '{user_request}'.",
                "assigned_agent": "reviewer",
                "status": "pending",
            })
            step_id += 1

        # Step 6: Memory Update & Reporting
        steps.append({
            "step_id": step_id,
            "title": "Update memory and report results",
            "description": "Persist durable discoveries to memory.md and present structured summary to user.",
            "assigned_agent": "supervisor",
            "status": "pending",
        })

        return {
            "objective": f"Fulfill user request: {user_request}",
            "reasoning": "Heuristically determined multi-stage execution plan." + (f" (LLM unavailable: {error_fallback})" if error_fallback else ""),
            "needs_research": is_research,
            "needs_project_discovery": True,
            "needs_coding": is_coding,
            "needs_computer": not (is_coding or is_research or is_inspection),
            "needs_verification": is_coding or is_testing,
            "is_conversational": False,
            "relevant_skills": skills,
            "target_path": target_path,
            "plan": steps,
        }

    def _extract_json(self, text: str) -> Optional[Dict[str, Any]]:
        """Extract JSON object from string with markdown fence handling."""
        try:
            return json.loads(text)
        except Exception:
            pass

        match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except Exception:
                pass

        match_raw = re.search(r"(\{.*\})", text, re.DOTALL)
        if match_raw:
            try:
                return json.loads(match_raw.group(1))
            except Exception:
                pass

        return None
