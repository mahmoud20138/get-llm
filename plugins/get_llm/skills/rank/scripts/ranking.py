"""Deterministic task-specific selection. No provider calls."""
from collections import defaultdict
from dataclasses import asdict, dataclass
from datetime import date
import math
from urllib.parse import urlsplit
if __package__:
    from .tiers import organize
else:
    from tiers import organize

PROFILES = ("simple", "moderate", "complex")
WEIGHTS = ((.45, .30, .25), (.60, .25, .15), (.85, .10, .05))
EFFORT = ("none", "minimal", "low", "medium", "high", "xhigh", "max")


@dataclass(frozen=True)
class Policy:
    budget: float | None = None
    latency: float | None = None
    total: float | None = None
    deadline: float | None = None
    accuracy: float = 0
    tools: tuple = ()
    allowed: tuple = ()
    deployments: tuple = ()

    def __post_init__(self):
        if not 0 <= self.accuracy <= 1:
            raise ValueError("Accuracy must be between 0 and 1")
        for n in (self.budget, self.latency, self.total, self.deadline):
            if n is not None and (not math.isfinite(n) or n <= 0):
                raise ValueError("Caps must be positive finite numbers")


def lower_bound(k, n):
    p = k / n
    z = 1.96
    return (p + z*z/(2*n) - z*math.sqrt((p*(1-p)+z*z/(4*n))/n))/(1+z*z/n)


def number(x):
    return type(x) in (int, float) and 0 <= x < 1e100


def matches(row, task, today):
    try:
        url = urlsplit(row["source"])
        if url.scheme != "https" or not url.hostname or url.username or row.get("public") is False:
            return "Missing public HTTPS citation"
        age = (today - date.fromisoformat(row["run_date"])).days
    except (ValueError, TypeError, KeyError, AttributeError):
        return "Invalid run date or source"
    if not 0 <= age <= 30:
        return "Outside 30-day window"
    for key in ("model", "effort", "benchmark"):
        value = row.get(key)
        if not isinstance(value, str) or not value.strip() or value.lower() in ("unknown", "unspecified", "n/a"):
            return "Missing " + key
    if row.get("family") != task["family"]:
        return "Different task family"
    if task["language"] != "any" and row.get("language") not in (task["language"], "any"):
        return "Different or unknown language"
    band = int(task["complexity"] >= 3) + int(task["complexity"] >= 6)
    if row.get("complexity") not in (None, PROFILES[band]):
        return "Different complexity"
    if band == 2 and not row.get("complexity"):
        return "Unverified complex task"
    required = task["input_tokens"] + task["reserve"]
    if not number(row.get("context")) or row["context"] < required:
        return "Insufficient verified context"
    for field, need in (("max_context", required), ("max_input", task["input_tokens"]),
                        ("max_output", task["reserve"])):
        if row.get(field) is not None and (not number(row[field]) or row[field] < need):
            return "Exceeded " + field
    n, k = row.get("cases"), row.get("passes")
    if type(n) is not int or type(k) is not int or not 30 <= n <= 10**10 or not 0 <= k <= n:
        return "Insufficient comparable outcomes"
    return None


def assess(row, task, policy, profile, floor):
    if row.get("available") is False or row.get("critical_failure") or row.get("unstable"):
        return None, "Unavailable or unreliable"
    if policy.allowed and row["model"] not in policy.allowed:
        return None, "Model not allowed"
    if policy.deployments and row.get("deployment") not in policy.deployments:
        return None, "Deployment not allowed"
    tools = row.get("tools") or []
    if not isinstance(tools, list) or any(t not in tools for t in policy.tools):
        return None, "Required capabilities missing"
    quality = lower_bound(row["passes"], row["cases"])
    if quality < floor:
        return None, "Below reliability floor"
    cost, speed = row.get("cost_usd"), row.get("p95_seconds")
    bound, timeout = row.get("bounded_usd"), row.get("bounded_seconds")
    rates = row.get("input_per_million"), row.get("output_per_million")
    generated = row.get("expected_output_tokens")
    if generated is not None and (not number(generated) or generated > task["reserve"]):
        return None, "Output estimate exceeds task reserve or is invalid"
    if any(v is not None and not number(v) for v in (cost, speed, bound, timeout, *rates)):
        return None, "Invalid price or timing"
    if cost is None and all(map(number, rates)):
        output = task["reserve"] if generated is None else generated
        cost = (task["input_tokens"] * rates[0] + output * rates[1])/1e6
        cost += sum(row.get(k) or 0 for k in ("tool_usd", "retry_usd", "verification_usd")
                    if number(row.get(k)))
    if bound is not None and cost is not None and bound < cost:
        return None, "Inconsistent cost bound"
    if timeout is not None and speed is not None and timeout < speed:
        return None, "Inconsistent time bound"
    for limit, value, label in ((policy.budget, bound, "budget"), (policy.total, bound, "total"),
                                (policy.latency, speed, "latency"), (policy.deadline, timeout, "deadline")):
        if limit and (value is None or value > limit):
            return None, "Exceeded or unknown " + label
    def efficiency(value, limit):
        return 0 if value is None else max(0, 1 - value / limit)
    q, c, s = WEIGHTS[profile]
    score = q*quality + c*efficiency(cost, policy.budget or (.05,.1,.5)[profile])
    score += s*efficiency(speed, policy.latency or (5,10,30)[profile])
    return dict(model=row["model"], effort=row["effort"], score=score, quality=quality,
                cost_usd=cost, p95_seconds=speed, bounded_usd=bound, bounded_seconds=timeout,
                evidence=row), None


def order(pair):
    effort = pair["effort"].lower()
    return (-pair["score"], *(math.inf if pair[k] is None else pair[k] for k in ("cost_usd","p95_seconds")),
            -pair["quality"], pair["evidence"].get("expected_output_tokens") if pair["evidence"].get("expected_output_tokens") is not None else math.inf,
            EFFORT.index(effort) if effort in EFFORT else len(EFFORT),
            pair["model"], effort, pair["evidence"]["source"])


def unique(pairs):
    best = {}
    for pair in sorted(pairs, key=order):
        best.setdefault(pair["model"], pair)
    return [dict(p, rank=i) for i,p in enumerate(best.values(), 1)]


def rank(task, records, policy, today):
    risk = ("low","medium","high").index(task["risk"])
    profile = max(risk, int(task["complexity"] >= 3) + int(task["complexity"] >= 6))
    floor = max(policy.accuracy, (.85,.90,.95)[risk])
    rejected, groups = [], defaultdict(list)
    out = dict(task, ranking=[], rejected=rejected, weights=WEIGHTS[profile], floor=floor,
               review_required=risk == 2, reason=task.get("blocked") or "")
    if out["reason"]:
        return out
    for index, row in enumerate(records):
        reason = matches(row, task, today)
        if reason:
            rejected.append([index,reason])
            continue
        key = (row["model"], row["effort"], str(row.get("deployment") or ""))
        pair, reason = assess(row, task, policy, profile, floor)
        groups[key].append((index,pair,reason))
    pairs = []
    for group in groups.values():
        # Conflicting comparable runs cannot be cherry-picked or added together.
        if any(reason for _,_,reason in group):
            rejected.extend([i, reason or "Conflicting evidence"] for i,_,reason in group)
        else:
            pairs.append(max((p for _,p,_ in group), key=order))
    out["ranking"] = unique(pairs)
    if not pairs:
        out["reason"] = "No verified fit" if groups else "Insufficient public evidence"
    if policy.total or policy.deadline:
        out["_options"] = pairs
    return out


def constrain(tasks, policy):
    """Exact serial schedule. Retain a frontier of non-dominated partial plans."""
    if not (policy.total or policy.deadline):
        return
    options = [sorted(task.pop("_options", []), key=order) for task in tasks]
    frontier = [(0, 0, 0, [])]
    for rows in options:
        if not rows:
            continue
        expanded = []
        for cost, duration, score, path in frontier:
            for row in rows:
                c = cost + (row["bounded_usd"] if policy.total else 0)
                d = duration + (row["bounded_seconds"] if policy.deadline else 0)
                if policy.total and round(c,12) > policy.total or policy.deadline and d > policy.deadline:
                    continue
                expanded.append((c, d, score + row["score"], path + [row]))
        frontier = []
        for item in sorted(expanded, key=lambda x: (-x[2], x[0], x[1])):
            if not any(c <= item[0] and d <= item[1] for c,d,_,_ in frontier):
                frontier.append(item)
    if not frontier:
        for task in tasks:
            if task["ranking"]:
                task.update(ranking=[], reason="No joint fit within project limits")
        return
    cost, duration, _, path = frontier[0]
    selected = iter(path)
    for task, rows in zip(tasks, options):
        if not rows:
            continue
        chosen = next(selected)
        # A substitute must fit with all other first choices unchanged.
        def fits(row):
            if policy.total and round(cost-chosen["bounded_usd"]+row["bounded_usd"],12) > policy.total:
                return False
            return not policy.deadline or duration-chosen["bounded_seconds"]+row["bounded_seconds"] <= policy.deadline
        alternatives = [r for r in rows if fits(r)]
        # Keep the same joint plan across ties, including equal-scoring options
        # with different spending bounds. Two substitutions may not fit together.
        alternatives.sort(key=lambda row: (row is not chosen, order(row)))
        best = {}
        for row in alternatives:
            best.setdefault(row["model"], row)
        task["ranking"] = [dict(row, rank=i) for i,row in enumerate(best.values(), 1)]


def recommend(project, catalog, policy, today):
    tasks = [rank(t, catalog["records"], policy, today) for t in project["tasks"]]
    constrain(tasks, policy)
    for task in tasks:
        rows = task["ranking"]
        organize(task,catalog,policy,today)
        known = [p for p in rows if p["cost_usd"] is not None]
        task["baselines"] = {
            "lowest_cost": min(known, key=lambda p:p["cost_usd"])["model"] if known else None,
            "highest_quality": max(rows, key=lambda p:p["quality"])["model"] if rows else None,
        }
        task["qualified_models"] = len(rows)
        if not rows:
            task["next_action"] = ("Resolve the requirement or dependency." if task.get("blocked")
                                   else "Check missing public results and binding constraints in the audit.")
    first = [t["ranking"][0] for t in tasks if t["ranking"]]
    totals = {}
    for key in ("cost_usd", "bounded_usd", "p95_seconds", "bounded_seconds"):
        totals[key] = sum(p[key] for p in first) if first and all(p[key] is not None for p in first) else None
    return dict(project, schema=2, policy_version="2.0", policy=asdict(policy), as_of=today.isoformat(),
                catalog={k:v for k,v in catalog.items() if k!="inventory"}, tasks=tasks,
                covered=len(first), serial_totals_for_covered=totals)
