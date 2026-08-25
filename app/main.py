"""Main entry point for JARVIS 2.0."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Add project root to sys.path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from app import __version__
from app.config import get_config
from app.interface.cli import JarvisCLI


def main() -> None:
    """Parse CLI arguments and run JARVIS."""
    parser = argparse.ArgumentParser(
        description="JARVIS — Autonomous Computer Agent & Software Architect",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "-c", "--command",
        type=str,
        help="Execute a single command or task non-interactively and exit.",
    )
    parser.add_argument(
        "--cwd",
        type=str,
        default=None,
        help="Starting working directory for task execution (defaults to workspace root).",
    )
    parser.add_argument(
        "-v", "--version",
        action="version",
        version=f"JARVIS v{__version__}",
    )

    args = parser.parse_args()

    cli = JarvisCLI()
    if args.cwd:
        cli.current_cwd = args.cwd

    if args.command:
        # Non-interactive one-shot execution
        cli.execute_command(args.command)
    else:
        # Interactive shell loop
        cli.run_interactive()


if __name__ == "__main__":
    main()
