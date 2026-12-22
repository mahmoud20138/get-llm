"""Standalone Get LLM installer. The build appends a compressed file table."""
import argparse
import base64
import json
import os
from pathlib import Path
import shlex
import sys
import zlib


def install(payload):
    if sys.version_info < (3, 12):
        raise SystemExit("Python 3.12 or newer is required.")
    parser = argparse.ArgumentParser(description="Install Get LLM without npm.")
    parser.add_argument("--prefix", type=Path, default=Path.home() / ".local")
    prefix = parser.parse_args().prefix.expanduser().resolve()
    files = json.loads(zlib.decompress(base64.b64decode(payload)))
    version = json.loads(files["package.json"])["version"]
    root = prefix / "lib" / "get-llm" / version
    windows = os.name == "nt"
    command = prefix / "bin" / ("get-llm.cmd" if windows else "get-llm")
    alias = command.with_name("fit.cmd" if windows else "fit")
    marker = "get-llm standalone launcher"
    if alias.is_symlink() or (alias.exists() and marker.encode() not in alias.read_bytes()[:128]):
        raise SystemExit(f"Refusing to replace an unrelated command: {alias}")
    if command.is_symlink() or (command.exists() and marker.encode() not in command.read_bytes()[:128]):
        raise SystemExit(f"Refusing to replace an unrelated command: {command}")
    for name, text in files.items():
        path = root / name
        if not path.resolve().is_relative_to(prefix) or path.is_symlink():
            raise SystemExit("Unsafe installation path")
        if path.exists() and path.read_bytes() != text.encode():
            raise SystemExit(f"Existing file differs: {path}. Choose a new --prefix.")
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(text.encode())
    entry = root / "bin" / "entry.py"
    if windows:
        interpreter = sys.executable.replace("%", "%%")
        script = f'@rem {marker}\r\n@"{interpreter}" -I -B "%~dp0..\\lib\\get-llm\\{version}\\bin\\entry.py" %*\r\n'
    else:
        script = f'#!/bin/sh\n# {marker}\nexec {shlex.quote(sys.executable)} -I -B {shlex.quote(str(entry))} "$@"\n'
    command.parent.mkdir(parents=True, exist_ok=True)
    command.write_bytes(script.encode())
    command.chmod(0o755)
    alias.write_bytes(script.encode())
    alias.chmod(0o755)
    print(f"Installed Get LLM {version} at {command}")
    if str(command.parent) not in os.environ.get("PATH", "").split(os.pathsep):
        print(f"Add {command.parent} to PATH or use the full command path.")
    print("Optional Codex integration: get-llm install-plugin")
