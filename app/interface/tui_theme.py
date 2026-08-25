import sys
from rich.console import Console
from rich.panel import Panel
from rich.theme import Theme

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

JARVIS_THEME = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "bold red",
    "success": "bold green",
    "agent": "bold magenta",
    "tool": "bold blue",
    "prompt": "bold bright_cyan",
    "subtle": "dim white",
})

console = Console(theme=JARVIS_THEME, highlight=False)

BANNER = """
   ╦╔═╗╦═╗╦  ╦╦╔═╗  ╔═╗╔═╗╔═╗╔╗╔╔╦╗
   ║╠═╣╠╦╝╚╗╔╝║╚═╗  ╠═╣║ ╦║╣ ║║║ ║ 
  ╚╝╩ ╩╩╚═ ╚╝ ╩╚═╝  ╩ ╩╚═╝╚═╝╝╚╝ ╩  2.0
  [dim]Autonomous Computer Agent & Software Architect[/dim]
"""


def print_banner() -> None:
    """Print styled JARVIS header banner."""
    console.print(Panel(BANNER.strip(), border_style="cyan", padding=(0, 2)))
