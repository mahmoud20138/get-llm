"""Offline, read-only project inventory and task sizing. No project imports."""
import ast
import hashlib
import os
import re
from collections import Counter, defaultdict
from pathlib import Path


LANG = {suffix: name for name, suffixes in {
    "python": ".py .pyi", "typescript": ".ts .tsx", "javascript": ".js .jsx .mjs",
    "rust": ".rs", "go": ".go", "java": ".java", "csharp": ".cs", "ruby": ".rb",
    "php": ".php", "swift": ".swift", "kotlin": ".kt", "cpp": ".cpp .hpp .cc",
    "c": ".c .h", "sql": ".sql", "html": ".html", "css": ".css", "vue": ".vue",
    "document": ".md .markdown .txt .rst", "config": ".json .toml .yaml .yml .xml",
}.items() for suffix in suffixes.split()}
SKIP = set("node_modules vendor build dist target coverage __pycache__ venv env out bin obj".split())
SECRET = re.compile(r"credential|secret|password|private[-_]?key|auth\.json|token[s]?\.|service[-_]?account|kubeconfig|\.env", re.I)
SENSITIVE = re.compile(r"(?i)(?:password|api[-_]?key|access[-_]?token|secret)\W*[:=]|BEGIN .*PRIVATE KEY|sk-[\w-]{18,}|ghp_\w{20,}")
RISK = re.compile(r"\b(auth\w*|permissions?|access control|privacy|personal data|pii|security|payments?|billing|money|refund\w*|delete|drop|migration\w*|password\w*|encrypt\w*|production|data loss|admin|roles?)\b", re.I)
FAMILIES = {
    "documentation": r"document\b|docs?\b|readme|documentation|write a guide",
    "testing": r"tests?\b|testing\b|coverage\b",
    "debugging": r"debug|diagnos|troubleshoot|fix\b|repair|regression|bug\b",
    "refactoring": r"refactor|restructure|simplify|optimi[sz]",
    "review": r"review|audit|inspect",
    "design": r"design|architect|plan\b|schema\b|specify",
    "discovery": r"investigate|research|clarify|explore",
}
STOP = set("the a an or and in to of for by with fix add create build implement write make new change update use should must shall from task user".split())


def words(s):
    return set(re.findall(r"\w+", re.sub(r"([a-z])([A-Z])", r"\1 \2", s).lower().replace("_", " "))) - STOP


def tokens(s):
    return (len(s.encode()) + 2) // 3


def inventory(root):
    files, skipped = {}, Counter()
    digest = hashlib.sha256()
    stack = [root]
    size = 0
    while stack:
        p = stack.pop()
        name = p.name.lower()
        try:
            if p.is_symlink() or os.path.isjunction(p):
                skipped["links"] += 1
                continue
            if SECRET.search(name) or (p != root and (name.startswith(".") or name in SKIP)):
                skipped["ignored"] += 1
                continue
            if p.is_dir():
                stack.extend(sorted(p.iterdir(), reverse=True))
                continue
            lang = LANG.get(p.suffix.lower())
            if not lang or name.endswith(("-lock.json", ".min.js", ".min.css", ".lock", "lock.yaml")) or not p.is_file():
                skipped["unsupported or generated"] += 1
                continue
            if p.stat().st_size > 1_000_000 or size >= 48_000_000:
                skipped["size limit"] += 1
                continue
            data = p.read_bytes()
            content = data.decode("utf-8-sig")
        except (OSError, UnicodeError):
            skipped["unreadable"] += 1
            continue
        if "\0" in content or SENSITIVE.search(content):
            skipped["binary or potentially sensitive"] += 1
            continue
        size += len(data)
        key = p.name if p == root else p.relative_to(root).as_posix()
        digest.update(key.encode() + b"\0" + hashlib.sha256(data).digest())
        files[key] = (content, lang)
    if not files:
        raise ValueError("No readable supported source or proposal files found.")
    return files, dict(skipped), digest.hexdigest()


def inspect_source(path, text, lang):
    symbols, imports, warnings = {}, set(), []
    if lang == "python":
        try:
            for node in ast.walk(ast.parse(text)):
                if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    symbols[node.name] = node.lineno
                elif isinstance(node, ast.Import):
                    imports.update(a.name.split(".")[-1] for a in node.names)
                elif isinstance(node, ast.ImportFrom):
                    imports.add((node.module or "").split(".")[-1])
                    imports.update(a.name for a in node.names)
        except (SyntaxError, RecursionError, ValueError):
            warnings.append("incomplete Python parse")
    else:
        for i, line in enumerate(text.splitlines(), 1):
            for sym in re.findall(r"\b(?:function|class|interface|struct|func|fn|const|enum)\s+(\w+)", line):
                symbols[sym] = i
            for ref in re.findall(r'''(?:from\s+|require\(\s*|import\s+|#include\s*)["']([^'"]+)''', line):
                imports.add(Path(ref).stem)
    if re.search(r"\b(?:import_module|__import__|eval|import)\s*\(", text):
        warnings.append("dynamic calls unresolved")
    return symbols, imports, warnings


def requirements(text):
    """Extract independent outcomes and keep their surrounding acceptance details."""
    section, current, fenced = "", None, False
    for n, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if s.startswith(("\x60\x60\x60", "~~~")):
            fenced = not fenced
        if not s or fenced:
            continue
        if s.startswith("#"):
            section = s.lstrip("# ")
            continue
        title = re.sub(r"^(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s*)?", "", s)
        if current and (line.startswith(("  ", "\t")) or re.match(r"(?i)(acceptance|given|when|then|depends on|constraint|verify)\b", title)):
            current["details"].append(title)
            continue
        if title != s or re.search(r"(?i)^(?:REQ[- ]?\d+|as a |add |build |create |design |implement |fix |support |provide |allow |enable |write )|\b(?:must|shall|should)\b", title):
            if current:
                yield current
            current = dict(title=title, line=n, section=section, details=[])
    if current:
        yield current


def dependency_cycles(graph):
    """Report DFS back edges without recursion on deep import graphs."""
    active, finished, cycles = set(), set(), []
    for root in graph:
        if root in finished:
            continue
        stack = [(root, iter(graph[root]))]
        active.add(root)
        while stack:
            node, edges = stack[-1]
            nxt = next(edges, None)
            if nxt is None:
                stack.pop()
                active.remove(node)
                finished.add(node)
            elif nxt in active:
                cycles.append([node, nxt])
            elif nxt not in finished:
                active.add(nxt)
                stack.append((nxt, iter(graph[nxt])))
    return cycles


def annotate_requirements(reqs):
    """Recognize direct modal conflicts without inferring semantic equivalence."""
    directives = defaultdict(lambda: defaultdict(list))
    for i, req in enumerate(reqs, 1):
        req["id"] = f"R{i}"
        req["actors"] = re.findall(r"(?i)\bas an? ([^,]+?)(?:,| I )", req["title"])
        req["conflicts"] = []
        title = re.sub(r"^req[- ]?\d+[:. ]*", "", req["title"].lower()).strip(" .")
        match = re.fullmatch(r"(.*?)\b(?:must|shall|should)\s+(not\s+)?(.+)", title)
        if match:
            subject, neg, action = match.groups()
            directives[subject, action][bool(neg)].append(req)
    for groups in directives.values():
        for neg in (True, False):
            for req in groups[neg]:
                req["conflicts"] = [other["id"] for other in groups[not neg]]


def classify(title, details, count, has_tests, blocked):
    topic = title.lower()
    hits = [(m.start(), key) for key, rule in FAMILIES.items() if (m := re.search(r"\b(?:" + rule + ")", topic))]
    family = min(hits)[1] if hits else "implementation"
    if blocked:
        family = "discovery"
    difficult = re.search(r"concurren|distributed|race condition|deadlock|consistency|transaction|rollback|across services|migration", topic)
    simple = re.search(r"\b(typo|label|rename|spelling|colour|color|formatting|copy)\b", topic)
    risk = "high" if RISK.search(title + " " + details) else "low" if simple or family in ("documentation", "testing") else "medium"
    parts = {
        "scope": 2 if count > 5 or difficult else int(count > 1),
        "reasoning": 2 if difficult or family in ("design", "debugging") and not simple else int(not simple),
        "ambiguity": 2 if blocked else int(not details and not simple),
        "verification": 2 if family in ("design", "discovery") else int(not has_tests and not simple),
    }
    return family, risk, parts


def analyze(path: Path | None, goals: list[str]) -> dict:
    if path is None:
        if not goals or not all(g.strip() for g in goals):
            raise ValueError("Describe the task to rank.")
        root = None
        files, skipped = {}, {}
        revision = hashlib.sha256("\0".join(goals).encode()).hexdigest()
    else:
        root = Path(path).absolute()
        if not root.exists():
            raise ValueError("Project path does not exist.")
        files, skipped, revision = inventory(root)
    index, graph, reverse = defaultdict(set), {}, defaultdict(set)
    nodes, reqs, source = {}, [], []
    for name, (text, lang) in files.items():
        if lang == "document":
            if not root.is_dir() or (Path(name).name.lower() != "requirements.txt" and re.search(r"(?i)spec|proposal|requirement|backlog|roadmap|prd|tasks", name)):
                reqs.extend(dict(r, file=name) for r in requirements(text))
        elif lang != "config":
            source.append(name)
        index[Path(name).stem].add(name)
        symbols, imports, warnings = inspect_source(name, text, lang)
        nodes[name] = dict(language=lang, lines=len(text.splitlines()), tokens=tokens(text),
                           symbols=symbols, warnings=warnings, test=bool(re.search(r"(?i)(^|[/_.-])tests?([/_.-]|$)|\.spec\.", name)))
        graph[name] = imports
    for name, imports in graph.items():
        graph[name] = sorted({p for ref in imports for p in index.get(ref, ()) if p != name})
        for p in graph[name]:
            reverse[p].add(name)
        if len(graph[name]) > 10:
            nodes[name]["warnings"].append("high fan-out")
    if not source and not reqs and not goals:
        for name, (text, lang) in files.items():
            if lang == "document":
                for n, line in enumerate(text.splitlines(), 1):
                    if line.strip() and not line.startswith("#"):
                        reqs.append(dict(title=line.strip(), file=name, line=n, section="", details=[]))
    annotate_requirements(reqs)
    jobs = [dict(title=g.strip(), details=[]) for g in goals if g.strip()] or reqs
    if not jobs:
        jobs = [dict(title="Clarify the intended project change", details=[], blocked="Provide a goal or requirements.")]
    tasks, mapped = [], set()
    terms = {p: words(p + " " + " ".join(nodes[p]["symbols"])) for p in source}
    for i, job in enumerate(jobs, 1):
        title = job["title"]
        keys = words(title)
        related = [job] if "file" in job else [r for r in reqs if keys & words(r["title"])]
        mapped.update(r["id"] for r in related)
        details = " ".join(d for r in related for d in r["details"])
        score = {p: len(keys & terms[p]) + 3 * int(p.lower() in title.lower()) for p in source}
        best = max(score.values(), default=0)
        direct = {p for p in score if score[p] == best and best}
        if not direct and source:
            direct = {p for p in source if keys & words(files[p][0])}
        if not direct and source:
            direct = set(source)
        context = set(direct)
        for p in direct:
            context.update(graph[p])
            context.update(reverse[p])
        # Trace transitive dependencies across the project, avoiding import cycles.
        pending = list(context)
        while pending:
            for ref in graph[pending.pop()]:
                if ref not in context:
                    context.add(ref)
                    pending.append(ref)
        context.update(p for p in files if Path(p).name.lower() in {
            "package.json","pyproject.toml","cargo.toml","go.mod","requirements.txt",
            "pom.xml","composer.json","agents.md","readme.md"} and "/" not in p)
        context.update(r["file"] for r in related)
        if not source and not related:
            context.update(files)
        tests = sorted(p for p in context if nodes[p]["test"])
        blocked = job.get("blocked", "")
        if re.search(r"(?i)\b(TBD|FIXME|undecided|to be decided)\b|\?\s*$", title + " " + details):
            blocked = "Clarify unresolved requirement."
        if re.search(r"(?i)handle refunds? safely", title) and not details:
            blocked = "Specify duplicate refund behavior."
        if any(r["conflicts"] for r in related):
            blocked = "Resolve contradictory requirements."
        family, risk, parts = classify(title, details, len(context), tests, blocked)
        langs = Counter(nodes[p]["language"] for p in sorted(direct))
        language = langs.most_common(1)[0][0] if langs else next((l for l in sorted(set(LANG.values())) if l in keys), "any")
        complexity = sum(parts.values())
        documents = {r["file"] for r in related}
        evidence_tokens = sum(nodes[p]["tokens"] for p in context - documents)
        evidence_tokens += sum(tokens(r["section"] + " " + r["title"] + " " + " ".join(r["details"])) for r in related)
        tasks.append(dict(id=f"T{i}", title=title, family=family, complexity=complexity, dimensions=parts,
                          risk=risk, language=language, input_tokens=512 + tokens(title) + evidence_tokens,
                          reserve=(1024, 2048, 4096)[(complexity > 2) + (complexity > 5)],
                          depends_on=sorted(set("T" + n for n in re.findall(r"(?i)depends on\s+[TR](\d+)", title + " " + details))),
                          blocked=blocked, evidence=sorted(context), requirements=[r["id"] for r in related],
                          tests_present=tests, independent_review=risk == "high", acceptance=details))
    ordered, done = [], set()
    while len(ordered) < len(tasks):
        ready = [t for t in tasks if t["id"] not in done and set(t["depends_on"]) <= done]
        if not ready:
            for t in tasks:
                if t["id"] not in done:
                    t["blocked"] = "Missing or cyclic dependency."
                    ordered.append(t)
            break
        for t in ready:
            if any(prev["blocked"] and prev["id"] in t["depends_on"] for prev in ordered):
                t["blocked"] = "Resolve blocked prerequisite."
            ordered.append(t)
            done.add(t["id"])
    return dict(revision=revision, files=nodes, graph=graph, skipped=skipped, tasks=ordered,
                languages=dict(Counter(lang for _, lang in files.values())),
                total_tokens=sum(n["tokens"] for n in nodes.values()), requirements=reqs,
                import_cycle_edges=dependency_cycles(graph),
                entry_points=[p for p in source if Path(p).stem in {"index", "app", "main", "server", "__main__"}],
                manifests=[p for p in files if Path(p).name.lower() in {
                    "package.json", "cargo.toml", "pyproject.toml", "pom.xml", "requirements.txt", "composer.json"}],
                unmapped=[r["id"] for r in reqs if r["id"] not in mapped],
                limitations=["Static heuristic analysis only. No tests executed. Token counts are estimates."])
