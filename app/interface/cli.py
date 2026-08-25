"""Interactive Terminal CLI for JARVIS."""

from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, Optional
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from rich.markdown import Markdown
from rich.table import Table
from app.config import get_config
from app.core.graph import get_jarvis_graph
from app.core.state import create_initial_state
from app.database.sqlite import get_db_manager
from app.interface.tui_theme import console, print_banner
from app.memory.manager import get_memory_manager
from app.runtime.logger import get_logger
from app.runtime.permission_manager import get_permission_manager


class JarvisCLI:
    """Interactive text-first command line interface for JARVIS."""

    def __init__(self) -> None:
        self.config = get_config()
        self.logger = get_logger()
        self.db = get_db_manager()
        self.perm_manager = get_permission_manager()
        self.memory_manager = get_memory_manager()
        self.conversation_id = f"conv_{uuid.uuid4().hex[:8]}"
        self.current_cwd = self.config.workspace.root
        self.conversation_history: List[Dict[str, str]] = []

        # Set up permission handler
        self.perm_manager.set_interactive_handler(self._handle_permission_prompt)

        # Set up log subscriber for real-time progress
        self.logger.subscribe(self._on_log_event)

        # Prompt session with persistent command history
        history_file = self.config.project_dir / "logs" / ".cli_history"
        history_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.session = PromptSession(history=FileHistory(str(history_file)))
        except Exception:
            self.session = None

    def _handle_permission_prompt(self, operation: str, details: Dict[str, Any]) -> bool:
        """Prompt user interactively for ASK policy operations."""
        console.print(f"\n[warning]⚠️  PERMISSION REQUIRED: Operation '[bold]{operation}[/bold]' requires authorization.[/warning]")
        if details:
            console.print(f"[subtle]Details: {details}[/subtle]")
        try:
            ans = input("Authorize this operation? [y/N]: ").strip().lower()
            return ans in ("y", "yes")
        except Exception:
            return False

    def _on_log_event(self, event: Dict[str, Any]) -> None:
        """Stream progress indicators to terminal."""
        evt_type = event.get("event", "")
        agent = event.get("agent", "")
        tool = event.get("tool")

        if evt_type == "tool_call":
            console.print(f"  [tool]⚙️  [{agent}][/tool] [dim]Executed tool:[/dim] [cyan]{tool}[/cyan]")
        elif evt_type == "research_start":
            console.print(f"  [agent]🔍 [{agent}][/agent] [dim]Researching documentation for task...[/dim]")
        elif evt_type == "project_discovery_start":
            console.print(f"  [agent]📁 [{agent}][/agent] [dim]Scanning workspace structure...[/dim]")
        elif evt_type == "worker_launch":
            console.print(f"  [agent]🚀 [{agent}][/agent] [dim]Launching autonomous terminal worker...[/dim]")
        elif evt_type == "verification_start":
            console.print(f"  [agent]🧪 [{agent}][/agent] [dim]Running independent verification checks...[/dim]")

    def run_interactive(self) -> None:
        """Start interactive command loop."""
        print_banner()
        console.print(f"[subtle]Workspace Root:[/subtle] [cyan]{self.current_cwd}[/cyan]")
        console.print("[subtle]Type your request or command. Type [bold]/help[/bold] for shortcuts, [bold]/exit[/bold] to quit.[/subtle]\n")

        while True:
            try:
                prompt_text = f"JARVIS ({Path(self.current_cwd).name or self.current_cwd})> "
                if self.session:
                    user_input = self.session.prompt(prompt_text).strip()
                else:
                    user_input = input(prompt_text).strip()

                if not user_input:
                    continue

                # Handle slash commands
                if user_input == "/exit":
                    console.print("[info]Powering down JARVIS. Good day, sir.[/info]")
                    break
                if user_input == "/help":
                    self._show_help()
                    continue
                if user_input == "/tasks":
                    self._show_tasks()
                    continue
                if user_input == "/projects":
                    self._show_projects()
                    continue
                if user_input == "/memory":
                    self._show_memory()
                    continue
                if user_input == "/clear":
                    os.system("cls" if os.name == "nt" else "clear")
                    continue
                if user_input.startswith("/cwd "):
                    new_path = user_input[5:].strip()
                    if os.path.exists(new_path):
                        self.current_cwd = new_path
                        console.print(f"[success]Working directory updated to:[/success] [cyan]{self.current_cwd}[/cyan]")
                    else:
                        console.print(f"[error]Path '{new_path}' does not exist.[/error]")
                    continue

                # Execute task through LangGraph
                self.execute_command(user_input)

            except (KeyboardInterrupt, EOFError):
                console.print("\n[info]Session interrupted. Exiting...[/info]")
                break
            except Exception as e:
                console.print(f"[error]Error: {str(e)}[/error]")

    def execute_command(self, user_request: str) -> None:
        """Execute a single task through the compiled LangGraph workflow."""
        task_id = f"task_{uuid.uuid4().hex[:8]}"

        console.print(f"\n[prompt]▶ Initializing Task [{task_id}]...[/prompt]")
        self.db.save_task(
            task_id=task_id,
            conversation_id=self.conversation_id,
            user_request=user_request,
            working_directory=self.current_cwd,
            status="RUNNING",
        )

        initial_state = create_initial_state(
            user_request=user_request,
            conversation_id=self.conversation_id,
            task_id=task_id,
            working_directory=self.current_cwd,
        )
        initial_state["messages"] = list(self.conversation_history)

        graph = get_jarvis_graph()

        try:
            # Run stateful workflow
            final_state = graph.invoke(initial_state)

            final_response = final_state.get("final_response", "Task completed.")
            status = final_state.get("status", "COMPLETED")

            # Update conversation history with user request and assistant reply
            self.conversation_history.append({"role": "user", "content": user_request})
            self.conversation_history.append({"role": "assistant", "content": final_response})

            # Trim history to last 20 turns to prevent prompt bloat
            if len(self.conversation_history) > 40:
                self.conversation_history = self.conversation_history[-40:]

            # If working directory was updated in state or discovered, persist
            if final_state.get("working_directory"):
                self.current_cwd = final_state["working_directory"]

            self.db.save_task(
                task_id=task_id,
                conversation_id=self.conversation_id,
                user_request=user_request,
                objective=final_state.get("objective"),
                working_directory=self.current_cwd,
                status=status,
                final_response=final_response,
                retry_count=final_state.get("retry_count", 0),
            )

            console.print("\n" + "=" * 60)
            console.print(Markdown(final_response))
            console.print("=" * 60 + "\n")

        except Exception as e:
            console.print(f"\n[error]Task execution failed: {str(e)}[/error]\n")
            self.db.save_task(
                task_id=task_id,
                conversation_id=self.conversation_id,
                user_request=user_request,
                status="FAILED",
                final_response=f"Error: {str(e)}",
            )

    def _show_help(self) -> None:
        """Print available CLI commands."""
        table = Table(title="JARVIS CLI Commands", border_style="cyan")
        table.add_column("Command", style="bold cyan")
        table.add_column("Description")
        table.add_row("/help", "Display available commands.")
        table.add_row("/tasks", "View recent task history.")
        table.add_row("/projects", "List detected software projects.")
        table.add_row("/memory", "Inspect hierarchical memory for current path.")
        table.add_row("/cwd <path>", "Change current active working directory.")
        table.add_row("/clear", "Clear terminal screen.")
        table.add_row("/exit", "Exit JARVIS.")
        console.print(table)

    def _show_tasks(self) -> None:
        """Print recent tasks table."""
        tasks = self.db.list_recent_tasks(limit=10)
        table = Table(title="Recent Task History", border_style="cyan")
        table.add_column("Task ID", style="bold")
        table.add_column("Request")
        table.add_column("Status", style="green")
        table.add_column("Created At", style="dim")
        for t in tasks:
            table.add_row(t["task_id"], t["user_request"][:50], t["status"], t.get("created_at", "")[:19])
        console.print(table)

    def _show_projects(self) -> None:
        """Scan and display detected projects."""
        from app.agents.project import ProjectAgent
        agent = ProjectAgent()
        projects = agent.scan_directory(self.current_cwd)
        table = Table(title=f"Detected Projects in {self.current_cwd}", border_style="cyan")
        table.add_column("Name", style="bold cyan")
        table.add_column("Path")
        table.add_column("Languages")
        table.add_column("Frameworks")
        table.add_column("Git", justify="center")
        table.add_column("Docker", justify="center")

        for p in projects:
            table.add_row(
                p["name"],
                p["path"],
                ", ".join(p.get("languages", [])),
                ", ".join(p.get("frameworks", [])),
                "✓" if p.get("has_git") else "-",
                "✓" if p.get("has_docker") else "-",
            )
        console.print(table)

    def _show_memory(self) -> None:
        """Display loaded memory.md context."""
        memories = self.memory_manager.load_context_for_task(self.current_cwd)
        if not memories:
            console.print(f"[info]No memory.md found for {self.current_cwd} or ancestors.[/info]")
            return

        for mem in memories:
            if mem.get("type") == "hierarchical_markdown":
                console.print(f"\n[bold cyan]--- Memory from: {mem.get('path')} ---[/bold cyan]")
                console.print(mem.get("content", "").strip())
