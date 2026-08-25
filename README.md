# JARVIS 2.0 — Autonomous Computer Agent & Software Architect

JARVIS is a local, text-first autonomous AI agent that acts as a personal computer operator and software-development assistant across your workspaces and drives (e.g. `E:\`, `C:\`, `D:\`).

Built in accordance with the official **JARVIS Architecture Specification**.

---

## 🏛️ Architecture Overview

```text
                         USER
                           │
                           ▼
                      TEXT / CLI
                           │
                           ▼
                  ┌─────────────────┐
                  │     JARVIS      │
                  │  LANGGRAPH CORE │
                  └────────┬────────┘
                           │
              ┌────────────┼────────────┐
              ▼            ▼            ▼
           MEMORY        SKILLS      RESEARCH
              │            │            │
              └────────────┼────────────┘
                           ▼
                     PROJECT DISCOVERY
                           │
                           ▼
                          PLAN
                           │
                           ▼
                    PROMPT BUILDER
                           │
                           ▼
                 INTEGRATED TERMINAL
                           │
                       subprocess
                           │
                           ▼
                AUTONOMOUS AGENT CLI
                           │
                           ▼
                        E:\...
                           │
                           ▼
                       EXECUTION
                           │
                           ▼
                       OBSERVER
                           │
                           ▼
                       VERIFIER
                           │
                  ┌────────┴────────┐
                  ▼                 ▼
                REPAIR            SUCCESS
                  │                 │
                  └───────┐         ▼
                          ▼      MEMORY
                       REPLAN       │
                          │         ▼
                          └────→ REPORT
                                    │
                                    ▼
                                   USER
```

---

## ✨ Key Features

1. **Stateful LangGraph Workflow**: Full task lifecycle tracking with explicit states (`JarvisState`), conditional branch routing, independent verification, and self-repair loops.
2. **Integrated Terminal Worker Runtime**: Robust subprocess/PTY-based execution in PowerShell or Bash with real-time stream capture and execution supervision.
3. **Structured Worker Prompts**: Injection-safe, structured prompts adhering to the Worker Prompt Contract (Role, Objective, CWD, Project Context, Memory, Research, Skills, Constraints, and `JARVIS_RESULT`).
4. **Hierarchical `memory.md`**: Multi-level context inheritance from drive roots (e.g. `E:\memory.md`) down through directory levels to individual project folders.
5. **Semantic Vector Memory (Qdrant)**: Local long-term semantic indexing and retrieval for cross-project discoveries and technical decisions.
6. **Domain Skills System**: Modular, discoverable packages in `skills/<skill-name>/SKILL.md` (Web Research, React, FastAPI, Docker, Git Workflow, Python Testing).
7. **Autonomous Project Detection**: Automatic stack, framework, language, Docker, and Git detection across workspaces.
8. **Runtime Permission Manager**: Hard security policy enforcement (`AUTO`, `ASK`, `DENY`) independent of LLM prompts.
9. **Rich Interactive CLI**: Full-featured terminal interface with live log streaming, command history, status tables, and markdown output.

---

## 📁 Repository Structure

```text
JarvisDaemon_2.0/
├── .venv/                      # Python virtual environment
├── app/
│   ├── main.py                 # Main entrypoint
│   ├── config.py               # Pydantic settings & YAML loaders
│   ├── core/
│   │   ├── state.py            # LangGraph typed state
│   │   ├── planner.py          # LLM & heuristic task planner
│   │   ├── prompt_builder.py   # Structured worker prompt builder
│   │   ├── router.py           # Conditional routing logic
│   │   ├── executor.py         # Sub-task execution coordinator
│   │   ├── verifier.py         # Independent verification engine
│   │   └── graph.py            # Master LangGraph workflow
│   ├── agents/
│   │   ├── supervisor.py       # Master orchestrator
│   │   ├── research.py         # Web & doc research agent
│   │   ├── project.py          # Workspace & tech stack scanner
│   │   ├── coding.py           # Implementation coordinator
│   │   ├── computer.py         # System automation agent
│   │   └── reviewer.py         # Test execution & diff reviewer
│   ├── tools/
│   │   ├── filesystem.py       # File reading, writing, editing, search
│   │   ├── terminal.py         # Persistent terminal commands
│   │   ├── git.py              # Git status, diff, commit, log
│   │   ├── web.py              # DuckDuckGo/Tavily search & fetching
│   │   ├── browser.py          # Browser automation
│   │   ├── docker.py           # Docker & compose tools
│   │   ├── python.py           # Python execution & test runner
│   │   └── memory.py           # Memory search and updates
│   ├── runtime/
│   │   ├── terminal_manager.py # Persistent sessions & stream buffers
│   │   ├── process_manager.py  # Process trees & monitoring
│   │   ├── permission_manager.py# Runtime policy enforcement
│   │   └── logger.py           # Structured JSONL logging
│   ├── memory/
│   │   ├── markdown_memory.py  # Hierarchical memory.md engine
│   │   ├── qdrant.py           # Vector embedding & semantic search
│   │   ├── retrieval.py        # Hybrid memory retrieval
│   │   └── manager.py          # Central memory facade
│   ├── skills/
│   │   ├── registry.py         # Skill registry
│   │   ├── loader.py           # SKILL.md parser
│   │   └── selector.py         # Intent-based skill selector
│   ├── workers/
│   │   ├── base.py             # AgentWorker interface
│   │   ├── integrated_terminal.py # Primary subprocess terminal worker
│   │   ├── claude_code.py      # Claude CLI wrapper
│   │   ├── gemini.py           # Gemini CLI wrapper
│   │   ├── codex.py            # Codex CLI wrapper
│   │   └── custom.py           # Configurable worker
│   ├── database/
│   │   ├── models.py           # SQLAlchemy Task, Project, Event models
│   │   └── sqlite.py           # SQLite connection & CRUD
│   └── interface/
│       ├── cli.py              # Interactive terminal CLI
│       └── tui_theme.py        # Rich styling & banner
├── skills/                     # Packaged domain skills
│   ├── web-research/SKILL.md
│   ├── react/SKILL.md
│   ├── fastapi/SKILL.md
│   ├── docker/SKILL.md
│   ├── git-workflow/SKILL.md
│   └── python-testing/SKILL.md
├── config/                     # Configuration files
│   ├── config.yaml
│   ├── agents.yaml
│   ├── tools.yaml
│   └── permissions.yaml
├── tests/                      # Unit & integration tests
├── run_jarvis.bat              # Windows batch launcher
├── run_jarvis.ps1              # PowerShell launcher
├── requirements.txt
├── .env
└── README.md
```

---

## 🚀 Quick Start

### 1. Setup & Installation

The virtual environment (`.venv`) is already created and ready.

To launch JARVIS interactively:
```cmd
run_jarvis.bat
```
or via PowerShell:
```powershell
.\run_jarvis.ps1
```
or directly via Python:
```bash
.\.venv\Scripts\python.exe -m app.main
```

### 2. Configuration (`.env`)

Configure your preferred LLM provider or search API key in `.env`:
```env
OPENAI_API_KEY="your-openai-key"
ANTHROPIC_API_KEY="your-anthropic-key"
GEMINI_API_KEY="your-gemini-key"
TAVILY_API_KEY="your-tavily-key"
WORKSPACE_ROOT="E:\"
```

*Note: JARVIS includes intelligent heuristic fallbacks and works offline or without API keys for file/terminal/git operations.*

---

## 💬 Example Commands

- **Workspace Inspection**:
  ```text
  JARVIS> Scan E:\web and tell me what projects are there.
  ```

- **Documentation Research**:
  ```text
  JARVIS> Research latest FastAPI authentication recommendations and show examples.
  ```

- **Implementation & Testing**:
  ```text
  JARVIS> Find the React project in E:\web\project-a, optimize performance and run tests.
  ```

- **CLI Slash Commands**:
  - `/tasks` — View recent task execution history.
  - `/projects` — List detected projects with tech stack details.
  - `/memory` — Inspect hierarchical memory files.
  - `/cwd <path>` — Switch active working directory.
  - `/help` — Display command cheat sheet.
  - `/exit` — Quit JARVIS.

---

## 🧪 Running Tests

To run the complete test suite:
```bash
.\.venv\Scripts\pytest.exe -v
```
