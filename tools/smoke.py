"""Exercise both distribution methods in isolated prefixes over loopback HTTP."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import json
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = os.name == "nt"
VERSION = json.loads((ROOT / "package.json").read_text())["version"]


def run(*args, **opts):
    return subprocess.run(args, capture_output=True, text=True, encoding="utf8", check=True, **opts).stdout


def verify(command, temp):
    assert run(command, "--version").strip() == "get-llm " + VERSION
    standalone = json.loads(run(command, "ask", "Design a refund workflow", "--inspect", cwd=temp))
    assert standalone["total_tokens"] == 0 and standalone["tasks"][0]["risk"] == "high"
    spec = ROOT / "examples/shop.md"
    info = json.loads(run(command, spec, "--inspect", cwd=temp))
    assert len(info["tasks"]) == 3
    output = run(command, spec, "--offline", "--cache", temp / "empty", cwd=temp)
    assert output.count("Insufficient public evidence") == 3
    skills = temp / "agent skills"
    for _ in range(2):
        run(command, "install-skill", "--dir", skills)
    skill = skills / "fit"
    alias = command.with_name("fit.cmd" if WINDOWS else "fit")
    assert "Top-tier" in run(alias, "Review search", "--project", spec, "--offline", cwd=temp)
    for asset in ("graph.py", "graph.html", "graph.css", "graph.js"):
        assert (skill / "scripts" / asset).stat().st_size > 0
    assert "--demo" in run(command, "serve", "--help")
    assert "name: fit" in (skill / "SKILL.md").read_text(encoding="utf8")
    assert json.loads(run(sys.executable, "-I", skill/"scripts/cli.py", spec, "--inspect"))["tasks"]
    messages = [
        {"id":1, "method":"initialize", "params":{"protocolVersion":"2025-11-25","capabilities":{},
                                                  "clientInfo":{"name":"test","version":"1"}}},
        {"method":"notifications/initialized"},
        {"id":2, "method":"tools/list"},
        {"id":3, "method":"tools/call","params":{"name":"inspect_project"}},
        {"id":4, "method":"tools/call","params":{"name":"rank_models","arguments":{
            "tasks":[{"title":"Test order filter","family":"testing"}]}}},
        {"id":5, "method":"tools/call","params":{"name":"inspect_project","arguments":{"root":".."}}},
        {"id":6, "method":"tools/call","params":{"name":"fit","arguments":{"task":"Review search"}}},
    ]
    wire = "".join(json.dumps(dict(m,jsonrpc="2.0"))+"\n" for m in messages)
    output = run(command,"mcp","--root",spec,"--offline",input=wire,cwd=temp)
    answers = [json.loads(line)["result"] for line in output.splitlines()]
    assert len(answers)==6 and answers[0]["serverInfo"]["version"]==VERSION
    assert {t["name"] for t in answers[1]["tools"]} == {"fit","inspect_project","rank_models","recent_models"}
    assert all(tier in answers[5]["content"][0]["text"] for tier in ("Top-tier","Mid-tier","Local"))
    assert len(json.loads(answers[2]["content"][0]["text"])["tasks"])==3
    assert not answers[3]["isError"] and "Test order filter" in answers[3]["content"][0]["text"]
    assert answers[4]["isError"]
    direct = run(command, "mcp", "--offline", input=wire, cwd=temp)
    results = [json.loads(line)["result"] for line in direct.splitlines()]
    assert results[2]["isError"] and not results[3]["isError"]
    assert "Test order filter" in results[3]["content"][0]["text"]
    if shutil.which("codex"):
        home = temp / "codex"
        home.mkdir()
        env = dict(os.environ, CODEX_HOME=str(home))
        run(command, "install-plugin", env=env, cwd=temp)
        assert "already installed and enabled" in run(command, "install-plugin", env=env, cwd=temp)
        summary = json.loads(run(shutil.which("codex"), "plugin", "list", "--marketplace",
                                 "get-llm-local", "--json", env=env, cwd=temp))
        assert summary["installed"][0]["enabled"]
    print("Verified", command)


def smoke():
    with TemporaryDirectory(prefix="get llm ") as folder:
        temp = Path(folder)
        npm = temp / "npm"
        run(shutil.which("npm"), "install", "-g", "--prefix", npm, "--no-fund", "--no-audit",
            ROOT / f"dist/get-llm-{VERSION}.tgz", cwd=temp)
        verify(npm / ("get-llm.cmd" if WINDOWS else "bin/get-llm"), npm)
        server = ThreadingHTTPServer(("127.0.0.1", 0),
                                     partial(SimpleHTTPRequestHandler, directory=str(ROOT / "dist")))
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            installer = temp / "install.py"
            run(shutil.which("curl"), "-fsSL", f"http://127.0.0.1:{server.server_port}/install.py",
                "-o", installer)
        finally:
            server.shutdown()
            server.server_close()
        assert installer.read_bytes() == (ROOT / "dist/install.py").read_bytes()
        prefix = temp / "standalone"
        for _ in range(2):
            run(sys.executable, "-I", installer, "--prefix", prefix)
        verify(prefix / "bin" / ("get-llm.cmd" if WINDOWS else "get-llm"), prefix)


if __name__ == "__main__":
    try:
        smoke()
    except subprocess.CalledProcessError as err:
        print(err.stdout, err.stderr)
        raise
