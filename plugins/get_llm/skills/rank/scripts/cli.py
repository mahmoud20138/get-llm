"""Rank models for tasks in a repository or specification."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
import unicodedata

if __package__:
    from .analyzer import analyze
    from .ranking import Policy, recommend
    from .sources import refresh, recent_models
else:
    # Isolated mode excludes the target repository and user site packages.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from analyzer import analyze
    from ranking import Policy, recommend
    from sources import refresh, recent_models

CACHE = Path.home() / ".cache" / "get-llm"


def clean(value):
    return "".join(c for c in value if not unicodedata.category(c).startswith("C")).strip()


def agent_analysis(path, raw):
    """Accept local task annotations only. No URLs, model choices or policy overrides."""
    if len(raw) > 256000:
        raise ValueError("Agent input exceeds 256 KB")
    rows = json.loads(raw)
    if not isinstance(rows, list) or not 1 <= len(rows) <= 200:
        raise ValueError("Expected a JSON array of 1–200 tasks")
    fields = {"title", "family", "risk", "complexity", "files", "depends_on", "blocked"}
    families = {"implementation", "debugging", "design", "testing", "refactoring",
                "documentation", "review", "discovery"}
    risks = ["low", "medium", "high"]
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() - fields:
            raise ValueError(f"Unsupported task input at T{i}")
        title = row.get("title")
        if not isinstance(title, str) or not clean(title) or len(title) > 500:
            raise ValueError(f"Invalid title at T{i}")
        for field in ("files", "depends_on"):
            values = row.get(field, [])
            if not isinstance(values, list) or not all(isinstance(x, str) for x in values):
                raise ValueError(f"Invalid {field} at T{i}")
        if not set(row.get("depends_on", [])) <= {f"T{n}" for n in range(1, i)}:
            raise ValueError("Task dependencies must reference earlier tasks")
        if not isinstance(row.get("blocked", ""), str):
            raise ValueError("Expected a short blocking reason")
        if row.get("risk", "low") not in risks or not isinstance(row.get("family","review"), str) or row.get("family","review") not in families:
            raise ValueError(f"Invalid risk or family at T{i}")
        level = row.get("complexity", 0)
        if type(level) is not int or not 0 <= level <= 8:
            raise ValueError("Complexity must be an integer from 0 to 8")
    project = analyze(path, [r["title"] for r in rows])
    blocked = set()
    for task in project["tasks"]:
        row = rows[int(task["id"][1:])-1]
        extra = set(row.get("files", [])) - set(task["evidence"])
        if extra - project["files"].keys():
            raise ValueError(f"Unknown or excluded evidence at {task['id']}")
        task["input_tokens"] += sum(project["files"][key]["tokens"] for key in extra)
        task["evidence"] = sorted(set(task["evidence"]) | extra)
        task["complexity"] = max(task["complexity"], row.get("complexity", 0))
        task["reserve"] = max(task["reserve"], (1024,2048,4096)[(task["complexity"]>2)+(task["complexity"]>5)])
        task["risk"] = max(task["risk"], row.get("risk","low"), key=risks.index)
        task["independent_review"] = task["risk"] == "high"
        task["family"] = row.get("family", task["family"])
        task["depends_on"] = sorted(set(task["depends_on"]) | set(row.get("depends_on", [])))
        task["blocked"] = task["blocked"] or row.get("blocked","")
        task["agent_input"] = row
    pending = {t["id"]: t for t in project["tasks"]}
    ordered = []
    while pending:
        ready = [t for t in pending.values() if not pending.keys() & set(t["depends_on"])]
        if not ready:
            raise ValueError("Cyclic task dependencies")
        for task in ready:
            if blocked.intersection(task["depends_on"]):
                task["blocked"] = "Resolve blocked prerequisite."
            if task["blocked"]:
                blocked.add(task["id"])
            ordered.append(pending.pop(task["id"]))
    project["tasks"] = ordered
    return project


def active_project(start=None):
    """Find the containing workspace without walking a home directory or drive."""
    here = (start or Path.cwd()).absolute()
    fallback = None
    for folder in (here,*here.parents):
        if folder in (Path.home(),Path(folder.anchor)) or folder.name.lower() in ("windows","system32","syswow64"):
            break
        if (folder/".git").exists():
            return folder
        if fallback is None and any((folder/name).is_file() for name in
                ("package.json","pyproject.toml","Cargo.toml","go.mod","pom.xml","README.md","spec.md","requirements.txt")):
            fallback = folder
    return fallback


def display(report, verified_only=False):
    blocks = []
    for task in report["tasks"]:
        lines = ["## " + clean(task["title"])]
        if not task["ranking"]:
            lines.append(clean(task["reason"]))
        if task.get("blocked"):
            blocks.append("\n".join(lines))
            continue
        for tier, group in task["tiers"].items():
            lines.append(tier)
            for item in group["verified"]:
                mark = " ★ Best fit" if item["rank"]==1 else ""
                lines.append(f'  #{item["rank"]} {clean(item["model"])} — {clean(item["effort"])}{mark}')
            if not verified_only and group["alternatives"]:
                label = "Unverified open weights · check hardware" if tier=="Local" else "Unverified catalog options"
                lines.append("  "+label)
                for item in group["alternatives"]:
                    lines.append(f'  • {clean(item["model"])} — {clean(item["effort"])}')
            elif not group["verified"]:
                lines.append("  No verified fit")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def list_models(argv, default_cache):
    parser = argparse.ArgumentParser(prog="get-llm models", description="Recent text model listings from models.dev")
    parser.add_argument("--provider", action="append", default=[], help="Exact provider ID (repeatable)")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--cache", type=Path, default=default_cache)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true")
    mode.add_argument("--refresh", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = recent_models(args.cache, args.provider, args.days, args.offline, args.refresh)
    except ValueError as err:
        parser.error(str(err))
    status = report["status"]
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(f"models.dev | {status['state']} | last success {status['last_success']} | {len(report['releases'])} listings")
        print(report["note"])
        for row in report["releases"]:
            print(clean("{release_date}  {provider}/{model}  {name}".format(**row)))
    return int(status["state"] == "error")


def main(argv=None, default_cache=CACHE):
    argv = list(sys.argv[1:] if argv is None else argv)
    serving = argv[:1] == ["serve"]
    if serving:
        argv.pop(0)
    if argv[:1] == ["models"] and (len(argv)==1 or argv[1].startswith(("--provider","--days","--json","--offline","--refresh","--cache","--help","-h"))):
        return list_models(argv[1:], default_cache)
    standalone = argv[:1] == ["ask"]
    if standalone:
        if len(argv) < 2 or argv[1].startswith("-"):
            print('Usage: get-llm ask "Describe the task" [--offline]')
            return 0 if len(argv)>1 and argv[1] in ("-h","--help") else 2
        argv = ["--goal", argv[1], *argv[2:]]
    elif argv and not argv[0].startswith("-") and not Path(argv[0]).exists():
        if ("/" not in argv[0] and "\\" not in argv[0]) or " " in argv[0]:
            argv = ["--goal", argv[0], *argv[1:]]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, dest="root", help="override automatic project discovery")
    parser.add_argument("--verified-only", action="store_true", help="hide unverified catalog alternatives")
    parser.epilog = 'Use get-llm serve --help for the 3D graph, models for releases or ask "Design a refund workflow" for a task.'
    if serving:
        parser.prog = "get-llm serve"
        parser.add_argument("--port", type=int, default=8765, help="localhost port (0 selects a free port)")
        parser.add_argument("--name", help="project display name")
        parser.add_argument("--open", action="store_true", help="open the graph in a browser")
        parser.add_argument("--demo", action="store_true", help="fictional example, no files or network")
    parser.add_argument("project", type=Path, nargs="?", help="repository directory or UTF-8 proposal")
    parser.add_argument("-g", "--goal", action="append", default=[], help="task to analyze (repeatable)")
    parser.add_argument("--agent-tasks", action="store_true", help="read agent task JSON from standard input")
    parser.set_defaults(inspect=False, audit=None, daily=False)
    if not serving:
        parser.add_argument("--inspect", action="store_true", help="show local project summary without network access")
        parser.add_argument("--audit", type=Path, help="write a new private local JSON report")
    parser.add_argument("--cache", type=Path, default=default_cache)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--offline", action="store_true", help="only read the public cache")
    mode.add_argument("--refresh", action="store_true", help="force a public data refresh")
    if not serving:
        mode.add_argument("--daily", action="store_true", help="keep refreshing at UTC midnight until stopped")
    parser.add_argument("--budget", type=float, help="hard USD cap per task")
    parser.add_argument("--total", type=float, help="hard USD cap for all covered tasks")
    parser.add_argument("--latency", type=float, help="maximum p95 seconds per task")
    parser.add_argument("--deadline", type=float, help="maximum bounded seconds for serial execution")
    parser.add_argument("--accuracy", type=float, default=0, help="minimum reliability lower bound, 0 to 1")
    for flag in ("tools","allowed","deployments"):
        parser.add_argument("--"+flag, action="append", default=[], help="repeat per "+flag[:-1]+" constraint")
    args = parser.parse_args(argv)
    if args.root:
        if args.project:
            parser.error("Specify one project path")
        args.project = args.root
    if not args.project and not standalone and (args.goal or args.agent_tasks):
        args.project = active_project()
    if serving:
        if args.demo and (args.project or args.goal or args.agent_tasks or args.name):
            parser.error("--demo cannot include real project data")
        if not (args.project or args.goal or args.agent_tasks or args.demo):
            args.project = Path.cwd()
    has_input = bool(args.project or args.goal or args.agent_tasks)
    if args.inspect and not has_input:
        parser.error("Specify a project or task")
    if args.agent_tasks and args.goal:
        parser.error("Use either --agent-tasks or --goal")
    if not has_input and not (serving or args.daily or args.refresh or args.offline):
        parser.error("Specify a project or --refresh")
    if args.daily and has_input:
        parser.error("--daily is a standalone refresh worker")
    try:
        policy = Policy(**{k: v for k,v in vars(args).items() if k in Policy.__dataclass_fields__})
        if serving:
            if __package__:
                from . import graph
            else:
                import graph
            if args.demo:
                return graph.serve(args.port, args.open, graph.demo)
            raw = sys.stdin.buffer.read(256001).decode("utf-8-sig") if args.agent_tasks else None
            def snapshot():
                current = agent_analysis(args.project, raw) if raw is not None else analyze(args.project, args.goal)
                catalog = refresh(args.cache, offline=args.offline, force=args.refresh)
                args.refresh = False
                report = recommend(current, catalog, policy, datetime.now(timezone.utc).date())
                if args.verified_only:
                    for task in report["tasks"]:
                        for group in task["tiers"].values():
                            group["alternatives"]=[]
                return graph.view(report, args.project, args.name)
            return graph.serve(args.port, args.open, snapshot)
        if args.agent_tasks:
            project = agent_analysis(args.project, sys.stdin.buffer.read(256001).decode("utf-8-sig"))
        else:
            project = analyze(args.project, args.goal) if has_input else None
        if args.inspect:
            summary = {k:project[k] for k in ("languages","entry_points","manifests","skipped",
                       "total_tokens","import_cycle_edges","unmapped","tasks")}
            print(json.dumps(summary, ensure_ascii=False))
            return 0
        while True:
            catalog = refresh(args.cache, offline=args.offline, force=args.refresh)
            if project:
                break
            print(json.dumps(catalog["status"], indent=2), flush=True)
            if not args.daily:
                return int(any(s["state"] in ("error", "missing") for s in catalog["status"]))
            time.sleep(86401 - time.time() % 86400)
        report = recommend(project, catalog, policy, datetime.now(timezone.utc).date())
        if args.audit:
            payload = json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)
            with args.audit.open("x", encoding="utf8") as stream:
                stream.write(payload + "\n")
        print(display(report,args.verified_only))
        return 0
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
