"""Entry point shared by npm and standalone installations."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    args = sys.argv[1:]
    if args == ["--version"]:
        print("get-llm", json.loads((ROOT / "package.json").read_text(encoding="utf8"))["version"])
        return 0
    if args == ["install-plugin"]:
        codex = shutil.which("codex")
        if not codex:
            print("Install Codex CLI first, then rerun get-llm install-plugin.", file=sys.stderr)
            return 1
        for command in (["marketplace", "add", "."], ["add", "get-llm@get-llm-local"]):
            result = subprocess.run([codex, "plugin", *command], cwd=ROOT)
            if result.returncode:
                return result.returncode
        return 0
    sys.path.insert(0, str(ROOT / "plugins/get_llm/skills/rank/scripts"))
    import cli
    if args in (["-h"], ["--help"]):
        print("get-llm install-plugin    Register and enable the bundled Codex skill")
        print("get-llm --version         Show installed version\n")
    sys.argv[0] = "get-llm"
    return cli.main(args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
