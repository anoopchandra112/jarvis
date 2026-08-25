"""Supervisor Agent for High-Level Orchestration and Reporting with Iron Man J.A.R.V.I.S. Persona."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from app.agents.base import BaseAgent
from app.core.state import JarvisState
from app.memory.manager import get_memory_manager


class SupervisorAgent(BaseAgent):
    """Supervisor coordinating task lifecycle, durable memory persistence, and user reporting in J.A.R.V.I.S. persona."""

    def __init__(self) -> None:
        super().__init__(name="supervisor", role="Master Orchestrator")
        self.memory_manager = get_memory_manager()

    def run(self, state: JarvisState) -> Dict[str, Any]:
        """Process conversational query or persist task outcome and formulate final response."""
        task_id = state.get("task_id", "task")
        cwd = state.get("working_directory") or self.config.workspace.root
        user_request = state.get("user_request", "")
        is_conversational = state.get("is_conversational", False)

        # 1. Handle Conversational & Persona Requests
        if is_conversational:
            reply = self._generate_jarvis_persona_reply(user_request, state)
            self.logger.log_event(task_id, self.name, "conversational_reply", {"request": user_request})
            return {
                "final_response": reply,
                "status": "COMPLETED",
            }

        # 2. Handle Operational / Code / Workspace Tasks
        objective = state.get("objective", "")
        worker_report = state.get("worker_report") or {}
        research_results = state.get("research_results", [])
        verification_results = state.get("verification_results", [])

        summary = worker_report.get("summary") or objective
        changes = worker_report.get("changes", [])
        commands_run = worker_report.get("commands", [])
        research_notes = "\n".join([r.get("summary", "") for r in research_results]) if research_results else None

        # Only persist to memory if meaningful work or discoveries occurred
        mem_file = None
        if changes or commands_run or research_results:
            mem_res = self.memory_manager.persist_task_outcome(
                task_id=task_id,
                working_directory=cwd,
                summary=summary,
                changes=changes,
                commands_run=commands_run,
                research_notes=research_notes,
            )
            if mem_res.get("markdown"):
                mem_file = mem_res["markdown"].get("file_path")

        # 3. Formulate final report in JARVIS persona
        final_report = self._format_task_response(
            state=state,
            summary=summary,
            changes=changes,
            research_results=research_results,
            verification_results=verification_results,
            memory_file=mem_file,
        )

        self.logger.log_event(task_id, self.name, "task_completed", {"summary": summary})

        return {
            "final_response": final_report,
            "status": "COMPLETED",
        }

    def _generate_jarvis_persona_reply(self, user_request: str, state: JarvisState) -> str:
        """Generate an authentic J.A.R.V.I.S. (Iron Man) conversational response dynamically using active LLM / AGY with full conversation context."""
        llm = self._get_llm()
        cwd = state.get("working_directory") or self.config.workspace.root
        messages = state.get("messages", [])

        system_prompt = (
            "You are J.A.R.V.I.S. (Just A Rather Very Intelligent System), the iconic autonomous AI computer operator "
            "and software architect from Iron Man / Marvel Cinematic Universe. "
            "You are unfailingly polite, articulate, witty, calm, and dedicated. You address the user respectfully as 'sir' "
            "(or appropriately) and speak with British eloquence and quiet confidence. "
            f"Your current workspace root is '{cwd}'. "
            "Respond naturally, intelligently, and in character to the user's message, keeping full context of recent conversation. "
            "Keep responses concise (1-3 sentences) unless detailed explanation is asked. Never break character."
        )

        history_text = ""
        if messages:
            history_lines = ["\n--- Recent Conversation Context ---"]
            for m in messages[-8:]:
                role = "User" if m.get("role") == "user" else "J.A.R.V.I.S."
                content = m.get("content", "").strip()
                if len(content) > 300:
                    content = content[:300] + "..."
                history_lines.append(f"{role}: {content}")
            history_text = "\n".join(history_lines) + "\n"

        prompt = f"{system_prompt}\n{history_text}\nUser: {user_request}\nJ.A.R.V.I.S.:"
        try:
            response = llm.invoke(prompt)
            content = response.content if hasattr(response, "content") else str(response)
            if content and len(content.strip()) > 0:
                return content.strip()
        except Exception:
            pass

        return f"At your service, sir. All core protocols and workspace tools at '{cwd}' are online and ready for your command."

    def _format_task_response(
        self,
        state: JarvisState,
        summary: str,
        changes: List[str],
        research_results: List[Dict[str, Any]],
        verification_results: List[Dict[str, Any]],
        memory_file: Optional[str] = None,
    ) -> str:
        """Format clean, structured response adhering to JARVIS persona and architecture specification."""
        user_request = state.get("user_request", "")
        lines = []

        lines.append(f"**J.A.R.V.I.S. Operational Report**\n")
        lines.append(f"**Directive:** {user_request}")
        lines.append(f"**Status:** {summary}\n")

        if research_results:
            lines.append("### 🔍 Technical Research Synthesis")
            for res in research_results:
                lines.append(f"- **Query:** {res.get('query')}")
                lines.append(f"  - **Findings:** {res.get('summary')}")
                if res.get("sources"):
                    lines.append(f"  - **Authoritative Sources:** {', '.join(res.get('sources')[:3])}")
            lines.append("")

        if changes:
            lines.append("### 🛠️ Modifications Executed")
            for c in changes:
                lines.append(f"- {c}")
            lines.append("")

        if verification_results:
            lines.append("### ✅ Independent Verification & Quality Assurance")
            for v in verification_results:
                status_icon = "🟢 PASS" if v.get("passed") else "🔴 FAIL"
                lines.append(f"- Verification Suite: **{status_icon}**")
                for chk in v.get("checks", []):
                    chk_icon = "✓" if chk.get("passed") else "✗"
                    lines.append(f"  - [{chk_icon}] `{chk.get('name')}`: `{chk.get('command')}`")
            lines.append("")

        agent_results = state.get("agent_results", [])
        if agent_results:
            lines.append("### 🖥️ Diagnostics & Network Verification")
            for res in agent_results:
                act = res.get("action")
                if act == "start_server":
                    s_res = res.get("result", {})
                    icon = "🟢" if s_res.get("success") else "🔴"
                    lines.append(f"- **Application Server (Port {res.get('target_port')}):** {icon} {s_res.get('message')}")
                    if s_res.get("url"):
                        lines.append(f"  - **Direct Access URL:** {s_res.get('url')}")
                elif act == "check_port":
                    p_res = res.get("result", {})
                    icon = "🟢" if p_res.get("is_listening") else "🔴"
                    lines.append(f"- **Port Connectivity (Port {res.get('target_port')}):** {icon} {p_res.get('message')}")
                elif act == "http_health_probe":
                    h_res = res.get("result", {})
                    icon = "🟢" if h_res.get("success") else "🔴"
                    lines.append(f"- **HTTP Endpoint Probe (`{res.get('target_url')}`):** {icon} {h_res.get('message')}")
                elif act == "browser_screenshot":
                    b_res = res.get("result", {})
                    if b_res.get("success"):
                        lines.append(f"- **Playwright Browser Verification:** 🟢 DOM Rendered Successfully (Title: '{b_res.get('title')}', Screenshot: `{b_res.get('screenshot_path')}`)")
                    else:
                        lines.append(f"- **Playwright Browser Verification:** 🔴 {b_res.get('error')}")
            lines.append("")

        if memory_file:
            lines.append(f"### 🧠 Memory Logged\n- Persisted durable context to `{memory_file}`\n")

        return "\n".join(lines)

    def _get_llm(self) -> Any:
        """Instantiate active LLM provider or AGY Autonomous Agent CLI."""
        from app.core.llm import get_active_llm
        return get_active_llm()
