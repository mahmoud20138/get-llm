"""Entry point shared by npm and standalone installations."""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins/get_llm/skills/rank"


def install_skill(args):
    parser = argparse.ArgumentParser(prog="get-llm install-skill")
    parser.add_argument("--dir", type=Path, default=Path.home() / ".agents/skills",
                        help="Agent's skills directory, e.g. ~/.claude/skills")
    target = parser.parse_args(args).dir.expanduser().resolve() / "get-llm"
    if target.is_symlink():
        parser.error("Refusing to replace a symbolic link")
    files = {"SKILL.md": (SKILL / "SKILL.md").read_text(encoding="utf8").replace(
        "name: rank\n", "name: get-llm\n", 1).encode()}
    for script in (SKILL / "scripts").iterdir():
        if script.suffix not in (".py", ".html", ".css", ".js") or not script.is_file():
            continue
        files[script.relative_to(SKILL)] = script.read_bytes()
    if target.exists():
        if all((target / k).is_file() and (target / k).read_bytes() == v for k,v in files.items()):
            print(f"Skill already installed at {target}")
            return 0
        parser.error(f"Existing directory differs. Move it aside before updating: {target}")
    target.mkdir(parents=True)
    for name, data in files.items():
        path = target / name
        path.parent.mkdir(exist_ok=True)
        with path.open("xb") as f:
            f.write(data)
    print(f"Installed Get LLM skill at {target}")
    return 0


def plugin_enabled(codex):
    """Preserve a working installation, including one from a local checkout."""
    listing = subprocess.run(
        [codex, "plugin", "list", "--marketplace", "get-llm-local", "--json"],
        cwd=ROOT, capture_output=True, encoding="utf8", errors="replace",
    )
    if listing.returncode:
        return False
    try:
        plugins = json.loads(listing.stdout).get("installed", [])
    except (json.JSONDecodeError, AttributeError):
        return False
    return isinstance(plugins, list) and any(
        isinstance(p, dict) and p.get("pluginId") == "get-llm@get-llm-local"
        and p.get("enabled") is True and p.get("installed") is True
        for p in plugins
    )


def main():
    args = sys.argv[1:]
    if args[:1] == ["install-skill"]:
        return install_skill(args[1:])
    if args == ["--version"]:
        print("get-llm", json.loads((ROOT / "package.json").read_text(encoding="utf8"))["version"])
        return 0
    if args == ["install-plugin"]:
        codex = shutil.which("codex")
        if not codex:
            print("Install Codex CLI first, then rerun get-llm install-plugin.", file=sys.stderr)
            return 1
        if plugin_enabled(codex):
            print("Get LLM is already installed and enabled in Codex.")
            return 0
        for command in (["marketplace", "add", "."], ["add", "get-llm@get-llm-local"]):
            result = subprocess.run([codex, "plugin", *command], cwd=ROOT)
            if result.returncode:
                return result.returncode
        return 0
    sys.path.insert(0, str(SKILL / "scripts"))
    import cli
    if args[:1] == ["mcp"]:
        sys.path.insert(0, str(ROOT / "bin"))
        from agent_server import serve
        return serve(args[1:], cli)
    if args in (["-h"], ["--help"]):
        print("get-llm install-skill     Install a portable Agent Skill")
        print("get-llm mcp --root PATH   Start the local MCP stdio server")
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
