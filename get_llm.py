"""Repository entry point for the same engine shipped with the Codex plugin."""
import sys
from pathlib import Path

from plugins.get_llm.skills.rank.scripts.cli import main


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    try:
        sys.exit(main(default_cache=Path(__file__).resolve().parent / ".local" / "cache"))
    except KeyboardInterrupt:
        sys.exit(130)
