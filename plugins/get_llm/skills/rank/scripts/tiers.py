"""Tiered presentation. Inventory options are never evidence for the ranker."""
from datetime import date
import re

TIERS = ("Top-tier", "Mid-tier", "Local")
# Conservative discovery list when a tier lacks comparable public runs.
# Match exact native families, omit aliases and require current catalog metadata.
HOSTED = {
    "openai": r"gpt-\d+(?:\.\d+)?-(astra|sol|terra|luna)",
    "anthropic": r"claude-(opus|sonnet|haiku)-[\d-]+",
    "google": r"gemini-(?:\d+-)?(neon|helium|carbon|hydrogen|argon)",
    "zai": r"(glm)-\d+\.\d+",
    "minimax": r"(minimax)-m[\d.]+",
}
LOCAL = re.compile(r"(?:qwen/qwen[\d.]+|google/gemma-4|openai/gpt-oss|mistralai/ministral)-(\d+)b(?:-a4b)?(?:-it|-2512)?$")


def tier(row):
    label = str(row.get("tier","")).lower()
    if label == "local" or str(row.get("deployment","")).lower() in ("local","on-device","ollama","llama.cpp"):
        return "Local"
    if label in ("top-tier","mid-tier"):
        return TIERS[0] if label == "top-tier" else TIERS[1]
    rate = row.get("output_per_million")
    return TIERS[0] if isinstance(rate,(int,float)) and rate >= 15 else TIERS[1]


def settings(row, level):
    choices = ("low","medium","high","xhigh","max")
    options = [o for o in row["controls"] if isinstance(o,dict)]
    for option in options:
        if option.get("type") == "effort":
            available = [v for v in choices if v in (option.get("values") or [])]
            if available:
                return min(available, key=lambda v:abs(choices.index(v)-level))
    if any(o.get("type")=="toggle" for o in options):
        return "on" if level else "off"
    return "default"


def candidates(task, catalog, policy, today):
    if task.get("blocked") or any((policy.budget,policy.latency,policy.total,policy.deadline,
                                  policy.accuracy,policy.tools,policy.deployments)):
        return []
    # A failed or conflicting benchmark must not reappear as an inventory fallback.
    seen = {r["model"].casefold() for r in catalog["records"]}
    seen.update(p["model"].casefold() for p in task["ranking"])
    level = max(int(task["complexity"]>=3)+int(task["complexity"]>=6),
                {"low":0,"medium":1,"high":2}[task["risk"]])
    required = task["input_tokens"]+task["reserve"]
    by_family = {}
    for r in catalog.get("inventory", []):
        if not r.get("tools") or r["release_date"]>today.isoformat():
            continue
        model,provider = r["model"],r["provider"]
        identifiers = {model,provider+"/"+model,r["name"],model.split("/")[-1]}
        if any(k.casefold() in seen for k in identifiers) or (policy.allowed and not identifiers.intersection(policy.allowed)):
            continue
        limits = r["limits"]
        if (limits.get("context") or 0)<required or (limits.get("output") or 0)<task["reserve"]:
            continue
        if limits.get("input") and limits["input"] < task["input_tokens"]:
            continue
        if level and not r["reasoning"]:
            continue
        if provider=="openrouter":
            match=LOCAL.fullmatch(model)
            if not match or not r["weights"]:
                continue
            size=int(match[1])
            if not 8<=size<=35:
                continue
            target=(9,20,27)[level]
            group="Local"
            family=model.split("/")[0]
            priority=abs(size-target)
            estimate=None
        elif provider in HOSTED:
            match=re.fullmatch(HOSTED[provider],model,re.I)
            if not match:
                continue
            family=provider+"/"+match[1]
            rates=r["rates"]
            inp,out=rates.get("input"),rates.get("output")
            if not all(isinstance(x,(int,float)) and x>0 for x in (inp,out)):
                continue
            group="Top-tier" if out>=15 else "Mid-tier"
            if level==2 and match[1] in ("haiku","luna"):
                continue
            if rates.get("context_over_200k") and task["input_tokens"]>200000:
                long=rates["context_over_200k"]
                inp,out=long.get("input") or inp,long.get("output") or out
            estimate=(inp*task["input_tokens"]+out*task["reserve"])/1e6
            priority=estimate
        else:
            continue
        item=dict(model=model,effort=settings(r,level),tier=group,estimated_usd=estimate,
                  provider=provider,release_date=r["release_date"],verified=False)
        key=("local" if group=="Local" else "hosted",family)
        order=(priority,-date.fromisoformat(r["release_date"]).toordinal(),model)
        # Prefer the latest revision per hosted family; local memory needs vary by size.
        if group!="Local":
            order=(order[1],priority,model)
        if key not in by_family or order<by_family[key][0]:
            by_family[key]=(order,priority,item)
    ordered = sorted(by_family.values(),key=lambda v:(v[1],v[2]["model"]))
    primary, repeats, providers = [], [], set()
    for _,_,item in ordered:
        key = item["tier"], item["provider"]
        (repeats if key in providers else primary).append(item)
        providers.add(key)
    return primary + repeats


def organize(task,catalog,policy,today):
    groups={name:{"verified":[], "alternatives":[]} for name in TIERS}
    for pair in task["ranking"]:
        pair["tier"]=tier(pair["evidence"])
        groups[pair["tier"]]["verified"].append(dict(model=pair["model"],effort=pair["effort"],rank=pair["rank"]))
    for option in candidates(task,catalog,policy,today):
        bucket=groups[option["tier"]]
        if len(bucket["verified"])+len(bucket["alternatives"])<3:
            bucket["alternatives"].append(option)
    task["tiers"]=groups
