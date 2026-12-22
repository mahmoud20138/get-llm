"""Produce an npm tarball, a Python installer and SHA-256 checksums."""
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tarfile
import zlib

root = Path(__file__).resolve().parent.parent
dist = root / "dist"
dist.mkdir(exist_ok=True)
run = subprocess.run([os.environ["npm_node_execpath"], os.environ["npm_execpath"],
                      "pack", "--ignore-scripts", "--pack-destination", str(dist), "--json"],
                     cwd=root, capture_output=True, text=True)
if run.returncode:
    raise SystemExit(run.stderr)
archive = dist / json.loads(run.stdout)[0]["filename"]
files = {}
with tarfile.open(archive) as tar:
    for member in tar:
        if not member.isfile():
            continue
        name = member.name.removeprefix("package/")
        if not member.name.startswith("package/") or ".." in Path(name).parts:
            raise ValueError(name)
        if name.endswith(".cjs") or name == "README.md":
            continue
        files[name] = tar.extractfile(member).read().decode("utf8")
for key in ("bin/entry.py", ".agents/plugins/marketplace.json",
            "plugins/get_llm/.codex-plugin/plugin.json", "plugins/get_llm/skills/rank/SKILL.md"):
    assert key in files, key
payload = base64.b64encode(zlib.compress(json.dumps(files, sort_keys=True).encode(), 9))
installer = dist / "install.py"
installer.write_bytes((root / "tools/installer.py").read_bytes() + b"\n\ninstall(" + repr(payload).encode() + b")\n")
checks = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in (archive, installer))
(dist / "SHA256SUMS").write_text(checks, encoding="ascii")
print(checks)
