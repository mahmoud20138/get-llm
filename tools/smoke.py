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
    spec = ROOT / "examples/shop.md"
    info = json.loads(run(command, spec, "--inspect", cwd=temp))
    assert len(info["tasks"]) == 3
    output = run(command, spec, "--offline", "--cache", temp / "empty", cwd=temp)
    assert output.count("Insufficient public evidence") == 3
    if shutil.which("codex"):
        home = temp / "codex"
        home.mkdir()
        env = dict(os.environ, CODEX_HOME=str(home))
        run(command, "install-plugin", env=env, cwd=temp)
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
