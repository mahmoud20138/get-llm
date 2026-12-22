"""Read public benchmark and catalog snapshots, without calling any models."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from hashlib import sha256
from http.client import HTTPException
from ipaddress import ip_address
import json
import os
from pathlib import Path
import re
import socket
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


AIDER = "https://raw.githubusercontent.com/Aider-AI/aider/main/aider/website/_data/polyglot_leaderboard.yml"
SWE = "https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/master/data/leaderboards.json"
MODELS = "https://models.dev/api.json"
LIMIT = 32 * 1024 * 1024


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def _host(url):
    if not isinstance(url, str):
        raise ValueError("Expected URL string")
    p = urlsplit(url)
    if (p.scheme != "https" or not p.hostname or p.username is not None
            or p.port not in (443, None) or p.query or p.fragment):
        raise ValueError("Expected public HTTPS URL without credentials or query")
    try:
        address = ip_address(p.hostname)
    except ValueError:
        return p.hostname
    if not address.is_global:
        raise ValueError("Not a public host")
    return p.hostname


def _download(url):
    host = _host(url)
    addresses = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ip_address(info[4][0]).is_global for info in addresses):
        raise ValueError("Not a public host")
    req = Request(url, headers={"User-Agent": "get-llm/1.0"})
    with build_opener(_NoRedirect()).open(req, timeout=15) as response:
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Source too large")
    return data.decode("utf-8-sig")


def _aider(text):
    # The published file is a flat list. Parse only simple scalar fields.
    for item in re.split(r"(?m)^- ", text)[1:]:
        fields = dict(re.findall(r"(?m)^(?:  )?(\w+):[ \t]*([^\r\n]+)", item))
        if not all(k in fields for k in ("model", "pass_num_1", "test_cases")):
            continue
        model = fields["model"].strip("'\" ")
        effort = fields.get("reasoning_effort")
        if effort and model.endswith(f" ({effort})"):
            model = model[:-(len(effort) + 3)]
        yield dict(model=model, effort=effort, run_date=fields.get("date"),
                   source=AIDER, benchmark="Aider Polyglot (first attempt)",
                   family="implementation", language="multilingual",
                   passes=int(fields["pass_num_1"]), cases=int(fields["test_cases"]),
                   agent=fields.get("versions"), run_id=fields.get("dirname"))


def _swe(data):
    for board in data["leaderboards"]:
        for row in board["results"]:
            models = [t[7:].strip() for t in row.get("tags", []) if t.startswith("Model: ")]
            if len(models) != 1 or not models[0]:
                continue  # Cannot attribute an ensemble result to one model.
            record = dict(model=models[0], effort=row.get("reasoning_effort"),
                          benchmark="SWE-bench " + board["name"], source=SWE,
                          family="debugging", agent=row.get("agent"),
                          run_id=row.get("folder"), submission_date=row.get("date"),
                          reported_percent=row.get("resolved"),
                          language={"Multilingual": "multilingual", "Multimodal": "javascript"}
                          .get(board["name"], "python"))
            # A leaderboard submission date alone does not establish run age.
            details = row.get("per_instance_details") or {}
            outcomes = [case.get("resolved") for case in details.values()]
            if outcomes and all(isinstance(value, bool) for value in outcomes):
                record.update(passes=sum(outcomes), cases=len(outcomes))
            yield record


def _invalid_number(value):
    raise ValueError("Non-finite number")


def _parse(url, text, releases=None):
    if url == AIDER:
        records = list(_aider(text))
    else:
        data = json.loads(text, parse_constant=_invalid_number)
        if url == MODELS:
            names = {f"{provider}/{model}" for provider, info in data.items()
                     for model in info["models"]}
            if not names:
                raise ValueError("Empty catalog")
            if releases is not None:
                for provider, info in data.items():
                    for model, item in info["models"].items():
                        if item.get("status") == "deprecated" or "text" not in item.get("modalities", {}).get("output", []):
                            continue
                        try:
                            released = date.fromisoformat(item["release_date"])
                        except (KeyError, ValueError, TypeError):
                            continue
                        releases.append(dict(provider=provider, model=model,
                                             name=item.get("name") or model, release_date=released.isoformat(),
                                             limits=item.get("limit") or {}, rates=item.get("cost") or {},
                                             weights=item.get("open_weights") is True, tools=item.get("tool_call") is True,
                                             reasoning=item.get("reasoning") is True,
                                             controls=item.get("reasoning_options") or []))
            return sorted(names), []
        if url == SWE:
            records = list(_swe(data))
        else:
            records = data["records"] if isinstance(data, dict) else data
            if not isinstance(records, list):
                raise ValueError("Expected array")
            for row in records:
                if not isinstance(row, dict) or not isinstance(row.get("model"), str) or not row["model"].strip():
                    raise ValueError("Missing model")
                row.setdefault("source", url)
                _host(row["source"])
                row["feed"] = url
    if not records and url in (SWE, AIDER):
        raise ValueError("No readable benchmark rows")
    return sorted({row["model"] for row in records}), records


def _snapshot(cache, url, offline, force, now):
    filename = cache / (sha256(url.encode()).hexdigest() + ".json")
    status = {"source": url, "last_success": None}
    snapshot = {"models": [], "records": []}
    try:
        saved = json.loads(filename.read_text(encoding="utf8"))
        if saved["url"] == url and saved["version"] == 1 and saved["at"] <= now:
            if isinstance(saved["models"], list) and isinstance(saved["records"], list):
                snapshot = saved
                status["last_success"] = saved["at"]
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        pass
    fresh = (status["last_success"] or "")[:10] == now[:10] and (url != MODELS or snapshot.get("metadata_version")==2)
    if offline or (fresh and not force):
        status["state"] = "cached" if status["last_success"] else "missing"
    else:
        try:
            releases = []
            models, rows = _parse(url, _download(url), releases)
            current = dict(version=1, url=url, at=now, models=models, records=rows)
            if url == MODELS:
                current["releases"] = releases
                current["metadata_version"] = 2
            payload = json.dumps(current, allow_nan=False)
            snapshot = current
            status.update(last_success=now, state="updated")
            cache.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=cache, delete=False, mode="w", encoding="utf8") as file:
                file.write(payload)
            Path(file.name).replace(filename)
        except (OSError, HTTPException, ValueError, TypeError, KeyError, AttributeError, OverflowError,
                RecursionError) as exc:
            status.update(state="error", error=type(exc).__name__)
    status.update(records=len(snapshot["records"]), models=len(snapshot["models"]))
    return status, snapshot


def recent_models(cache, providers=(), days=30, offline=False, force=False):
    """Catalog dates identify releases only. Never turn them into benchmark evidence."""
    if type(days) is not int or not 1 <= days <= 365:
        raise ValueError("Expected 1 to 365 days")
    if not isinstance(providers, (list, tuple)) or not all(isinstance(p, str) for p in providers):
        raise ValueError("Expected a list of provider IDs")
    now = datetime.now(timezone.utc)
    status, snapshot = _snapshot(Path(cache), MODELS, offline, force, now.isoformat())
    if "releases" not in snapshot:
        raise ValueError("Release data unavailable. Retry online with --refresh.")
    rows = [{k:r[k] for k in ("provider","model","name","release_date")} for r in snapshot["releases"]
            if (not providers or r["provider"] in providers)
            and 0 <= (now.date() - date.fromisoformat(r["release_date"])).days < days]
    rows.sort(key=lambda r: (-date.fromisoformat(r["release_date"]).toordinal(), r["provider"], r["model"]))
    return {"status": status, "as_of": now.date().isoformat(), "days": days,
            "releases": rows, "note": "Catalog dates only. Benchmark eligibility is checked separately."}


def refresh(cache: Path, offline=False, force=False):
    """Refresh once per UTC day on use. A failed fetch preserves the last good data."""
    now = datetime.now(timezone.utc).isoformat()
    urls = [MODELS, AIDER, SWE]
    result = {"status": [], "records": []}
    for url in os.environ.get("GET_LLM_FEEDS", "").split(","):
        url = url.strip()
        if not url:
            continue
        try:
            _host(url)
        except ValueError:
            result["status"].append({"state": "error", "error": "Invalid feed URL"})
            continue
        if url not in urls:
            urls.append(url)
    names = set()
    seen = set()
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_snapshot, Path(cache), url, offline, force, now) for url in urls]
        for future in futures:
            status, snapshot = future.result()
            if status.get("source") == MODELS:
                result["inventory"] = snapshot.get("releases", [])
            result["status"].append(status)
            names.update(snapshot["models"])
            for row in snapshot["records"]:
                key = json.dumps({k: v for k, v in row.items() if k != "feed"}, sort_keys=True)
                if key not in seen:
                    result["records"].append(row)
                    seen.add(key)
    result["models"] = sorted(names)
    return result
