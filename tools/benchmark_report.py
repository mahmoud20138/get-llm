"""Reproduce the historical README comparisons. Never writes to the ranking cache."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from plugins.get_llm.skills.rank.scripts.sources import _aider, _download

SWE = "https://raw.githubusercontent.com/SWE-bench/swe-bench.github.io/e355da6085adfdb56c32ec020d816979b49e6c20/data/leaderboards.json"
AIDER = "https://raw.githubusercontent.com/Aider-AI/aider/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/website/_data/polyglot_leaderboard.yml"
REPOS = ("django", "sympy", "scikit-learn", "matplotlib", "pytest-dev")
MODELS = {
    "claude-4-5-opus": "Claude Opus 4.5",
    "gemini-3-flash-preview": "Gemini 3 Flash Preview",
    "minimax-m2.5": "MiniMax M2.5",
    "glm-5": "GLM-5",
    "gpt-5-2": "GPT-5.2",
    "claude-sonnet-4-5-20250929": "Claude Sonnet 4.5",
    "kimi-k2.5": "Kimi K2.5",
    "deepseek-v3.2": "DeepSeek V3.2",
    "claude-haiku-4-5-20251001": "Claude Haiku 4.5",
}


def print_swe():
    data = json.loads(_download(SWE))
    board = next(b for b in data["leaderboards"] if b["name"] == "Verified")
    cohort = [r for r in board["results"] if r.get("folder","").startswith("20260217_mini-v2.0.0_")
              and r.get("reasoning_effort") == "high"]
    ids = set(cohort[0]["per_instance_details"])
    assert len(ids) == 500 and len(cohort) == 9
    for row in cohort:
        model, = [t[7:].strip() for t in row["tags"] if t.startswith("Model: ")]
        cases = {k:v["resolved"] for k,v in row["per_instance_details"].items()}
        assert ids == cases.keys() and all(type(v) is bool for v in cases.values())
        assert sum(cases.values()) / 5 == row["resolved"]
        parts = [[v for k,v in cases.items() if k.startswith(repo+"__")] for repo in REPOS]
        print("|", MODELS[model], "|", f'{row["resolved"]:.1f}%', "|",
              " | ".join(f"{sum(part)}/{len(part)}" for part in parts), "|")


def print_aider():
    for row in _aider(_download(AIDER)):
        if row["model"] in ("gpt-5","o3-pro","o3","grok-4") and row["effort"]:
            n, k = row["cases"], row["passes"]
            print(f'| {row["model"]} | {row["effort"]} | {row["run_date"]} | {k}/{n} | {k/n:.1%} |')


if __name__ == "__main__":
    print_swe()
    print_aider()
