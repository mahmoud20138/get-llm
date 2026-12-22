"""Read-only, loopback-only graph of one project. No filesystem routes."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import webbrowser

ASSETS = {"/": ("graph.html", "text/html"), "/style.css": ("graph.css", "text/css"),
          "/graph.js": ("graph.js", "text/javascript")}


def view(report, project, label=None):
    identity = str(project.absolute()) if project else "standalone:" + (label or "")
    tasks = []
    for task in report["tasks"]:
        item = {field: task.get(field) for field in
                ("id", "title", "family", "risk", "complexity", "depends_on", "reason",
                 "acceptance", "blocked", "input_tokens", "reserve")}
        item["models"] = [dict(name=m["model"], effort=m["effort"],tier=m.get("tier","Mid-tier")) for m in task["ranking"]]
        item["tiers"] = task.get("tiers",{})
        tasks.append(item)
    name = "Task workspace"
    if project:
        name = project.stem if project.is_file() else project.absolute().name
    return dict(name=label or name,
                key=hashlib.sha256(identity.encode()).hexdigest(), revision=report["revision"],
                date=report["as_of"], tasks=tasks, demo=False)


def demo():
    rows = [
        ("Design the order schema", "design", "Atlas", "high", "medium", 5, []),
        ("Build order search", "implementation", "Orbit", "medium", "medium", 4, ["T1"]),
        ("Test pagination", "testing", "Pico", "low", "low", 2, ["T2"]),
        ("Review refund handling", "review", "Atlas", "high", "high", 6, ["T1"]),
    ]
    tasks = []
    for i, (title, family, name, effort, risk, complexity, deps) in enumerate(rows, 1):
        tasks.append(dict(id=f"T{i}", title=title, family=family, risk=risk, complexity=complexity,
                          depends_on=deps, models=[dict(name=name, effort=effort),
                                                 dict(name="Nova", effort="high")],
                          acceptance="", reason="", blocked=""))
    return dict(name="Northwind Shop", key="demo", revision="demo", date="Sample data",
                tasks=tasks, demo=True)


def create_server(port, snapshot):
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            host = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != host or self.headers.get("Origin", "http://"+host) != "http://"+host:
                self.send_error(403)
                return
            if self.path in ASSETS:
                filename, mime = ASSETS[self.path]
                content = Path(__file__).with_name(filename).read_bytes()
            elif self.path == "/project" and self.headers.get("X-Get-LLM") == "graph":
                mime = "application/json"
                try:
                    with lock:
                        content = json.dumps(snapshot(), allow_nan=False).encode()
                except (ValueError, OSError):
                    self.send_error(422, "Could not read project or sources")
                    return
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'")
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(port, open_browser, snapshot):
    if not 0 <= port <= 65535:
        raise ValueError("Port must be 0 to 65535")
    with create_server(port, snapshot) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"Fit graph at {url}  (Ctrl+C to stop)", flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0
