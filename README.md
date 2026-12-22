<p align="center">
  <img src="docs/get-llm.svg" width="100%" alt="Fit — Choose a model and reasoning level for each project task. CLI, MCP and Agent Skills.">
</p>

<p align="center">
  <a href="#quick-start"><img alt="Python 3.12 or newer" src="https://img.shields.io/badge/Python-3.12%2B-66eed8?style=flat-square&amp;labelColor=191933"></a>
  <a href="#ai-agent-plugins"><img alt="Agent plugins" src="https://img.shields.io/badge/Agent-plugins-b69aff?style=flat-square&amp;labelColor=191933"></a>
  <a href="#benchmark-coverage"><img alt="Public benchmarks from the last 30 days" src="https://img.shields.io/badge/Public%20benchmarks-30%20days-ffa870?style=flat-square&amp;labelColor=191933"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#3d-task-graph">3D graph</a> ·
  <a href="#command-reference">All options</a> ·
  <a href="#ai-agent-plugins">AI agent plugins</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#worked-example">Worked example</a> ·
  <a href="#recent-models">Recent models</a> ·
  <a href="#model-scores-by-task">Model scores</a> ·
  <a href="#opencode-live-test">OpenCode test</a>
</p>

# Fit

**Ask “Fit, which models should I use to add order search?”** Fit analyzes your task in the active project, compares reasoning levels and groups options into three tiers. The best verified fit can come from any tier.

## Quick start

Install with Node.js 18+ and Python 3.12+. The original `get-llm` command and GitHub repository remain available.

~~~sh
npm install -g --install-links github:mahmoud20138/get-llm
fit install-skill
~~~

Restart your agent and ask for **Fit**. In a terminal, run one command from anywhere inside your repository.

~~~sh
fit "Add order search and pagination"
~~~

Fit looks upward for the Git root or a project manifest. It indexes supported files locally, traces imports and checks related requirements and tests. It estimates the relevant context without sending the entire repository to a model. Run `fit "Add search" --project ./shop` to choose the root explicitly, or `fit ask "Design an order filter"` to skip the project scan. A folder without a detected project falls back to task-only analysis.

### How to read the results

| Tier | Meaning |
| --- | --- |
| **Top-tier** | Premium hosted models. Extra cost must earn a better task score. |
| **Mid-tier** | Lower-cost hosted options, including economical models for routine tasks. |
| **Local** | Local deployments or separately labeled open-weight candidates. Verify memory, runtime and context on your device. |

Every qualified model appears once. **★ Best fit** marks the global winner. Fit uses the expected generated token count when published, otherwise the output reserve, to estimate cost from token prices. Ties favor lower cost, faster responses, fewer expected tokens and lower reasoning effort. Subscription quotas and actual hardware use are not measured.

For verified runs, local deployment takes precedence, followed by the feed's `tier`. Otherwise an output rate of at least $15 per million tokens maps to Top-tier. Other hosted results, including unknown prices, use Mid-tier. These are presentation categories, not quality grades.

**When evidence is sparse**, Fit lists up to three total options per underfilled tier by adding clearly marked **unverified catalog alternatives**. Use `--verified-only` to hide them. The strict 30-day public benchmark rule still applies to recommendations. Catalog options never count as verified matches or become the graph's selected model.

Example of the **unverified** fallback for order search, condensed from a live catalog lookup. Available IDs change with the catalog.

| Top-tier | Mid-tier | Local open weights |
| --- | --- | --- |
| Gemini 4 Neon · medium | Claude Haiku 5.5 · medium | GPT-OSS 20B · medium |
| Claude Opus 5.6 · medium | GPT-6 Luna · medium | Gemma 4 26B · on |
| GPT-6.3 Astra · medium | MiniMax M4 · medium | Qwen3 14B · on |

The [discovery rules](plugins/get_llm/skills/rank/scripts/tiers.py) use selected model families, catalog context limits, supported controls and estimated cost. Local suggestions use approximate parameter-size targets of 9B, 20B and 27B by task profile. This is an inventory aid, not a performance test. Hard cost, timing, accuracy, tool or deployment requirements suppress the fallback. A blocked requirement must be resolved first.

## 3D task graph

Run one of these commands in your terminal. The first opens a fictional example so you can explore the graph without a benchmark feed. The second uses your project and the same qualification checks as the CLI.

~~~sh
fit serve --demo --open
~~~

~~~sh
fit serve . --name "Storefront" -g "Add order search" -g "Test pagination" --open
~~~

![Get LLM graph showing the fictional Northwind Shop project, four tasks, model choices and a progress panel](docs/task-graph.png)

**Read from left to right.** The orange node is your project. Each purple task leads to its highest-ranked model in green. A dashed line to a gray node means no verified choice. The panel explains why and lists all alternatives when available. The screenshot uses fictional data.

1. **Explore.** Drag to orbit, scroll to zoom or focus the graph and use the arrow keys. Reset view restores the camera. Select a task or its model. The menu and previous/next controls reach tasks outside the visible group.
2. **Start.** Choose **Copy start prompt** and paste it into your agent. The prompt includes the project, task, prerequisites, acceptance criteria and best model with its thinking level when available. Choose the model in your agent. Nothing is sent or executed automatically.
3. **Resume.** Enter a progress note or mark the task **In progress**. Reopen the same address in the same browser profile, select the task and choose **Copy resume prompt**. For completed work, choose **Copy review prompt**. When the source revision changes, check your saved note before continuing.

The server listens only on `http://127.0.0.1:8765/` by default. Press **Reload** to analyze the source again and check the daily cache. Stop with **Ctrl+C**. A port change creates a separate browser storage location. Notes and progress are local to the browser, keyed by project and task title. Avoid secrets. A renamed task can lose its association. Use a distinct `--name` for standalone workspaces. Anyone with access to the same browser profile or local service may see project information.

## Command reference

The `fit` and `get-llm` commands are interchangeable. From a source checkout, `python get_llm.py` also supports analysis, model listings, cache management and the graph. Use the installed executable for MCP and installer commands.

| Command | Purpose |
| --- | --- |
| `fit "TASK"` | Discover project context automatically. Use `--project PATH` to override discovery and `--verified-only` to hide unverified options. |
| `get-llm PATH` | Analyze a directory or UTF-8 proposal. Use `.` for the working directory. |
| `get-llm ask "TASK"` | Rank a standalone description without scanning a folder. |
| `fit serve [PATH]` | Start the graph. Defaults to the current directory when no tasks or demo are supplied. |
| `fit models` | List recent text-model releases separately from rankings. |
| `fit mcp` | Start a local agent tool server over standard input/output. |
| `fit install-skill` | Install a portable skill in `~/.agents/skills/fit`. |
| `get-llm install-plugin` | Register the marketplace and enable Get LLM in Codex. |
| `get-llm --version` | Print the installed package version. |
| `get-llm -h` or `--help` | Show help. Also available for `ask`, `serve`, `models`, `mcp` and `install-skill`. |

### Analysis and graph options

| Option | Behavior |
| --- | --- |
| `-g TEXT`, `--goal TEXT` | Repeat for separate tasks. With no path, analyze only the supplied text. |
| `--agent-tasks` | Read up to 200 tasks as a UTF-8 JSON array on stdin, up to 256,000 bytes. Mutually exclusive with goals. |
| `--inspect` | Print the local project summary as JSON and skip ranking and network access. CLI analysis only. |
| `--audit PATH` | Write a new private JSON report alongside normal CLI output. Never overwrites an existing file. Unavailable in graph mode. |
| `--accuracy N` | Minimum reliability lower bound from 0 to 1. Risk-specific floors still apply. |
| `--budget USD`, `--total USD` | Positive hard cost caps per task and across covered tasks. Published upper bounds required. |
| `--latency SECONDS`, `--deadline SECONDS` | Maximum p95 per task and bounded total time for serial execution. |
| `--tools NAME` | Repeat for every required tool capability. |
| `--allowed MODEL` | Repeat to list allowed model IDs. |
| `--deployments NAME` | Repeat to list permitted deployments. |
| `--cache DIR` | Override the public cache directory for analysis, graph or model lookup. |
| `--offline` | Read cached data only. Without a task or path, show cache status. |
| `--refresh` | Force a refresh at the next lookup. Without a task or path, refresh and show status. |
| `--daily` | Run the standalone foreground refresh worker until interrupted. No project input. |

Choose only one of `--offline`, `--refresh` and `--daily`. The graph accepts the first two. Inspection skips network operations even if a refresh was requested.

<details>
<summary><strong>Agent task JSON example</strong></summary>

~~~json
[
  {"title":"Add order search","family":"implementation","risk":"medium","complexity":3},
  {"title":"Test pagination","family":"testing","depends_on":["T1"]}
]
~~~

Use `get-llm . --agent-tasks < tasks.json` in a POSIX shell or `Get-Content tasks.json -Raw | get-llm . --agent-tasks` in PowerShell. Insert `serve` before the path to visualize the tasks. The graph reads stdin once at startup.

Only `title` is required. Optional fields are `family`, `risk`, `complexity` (0–8), `files` (project-relative paths), `depends_on` (earlier task IDs) and `blocked` (a reason). The engine keeps the higher risk and complexity when static analysis disagrees with the agent.

</details>

### Options by command

| Command | Options |
| --- | --- |
| `serve` | `--open` launches the browser. `--port N` chooses the port, with 0 for automatic selection. `--name TEXT` overrides the project label. `--demo` shows isolated fictional data without project or benchmark requests. |
| `models` | `--provider ID` is repeatable. `--days N` accepts 1–365 UTC calendar days, default 30. `--json` prints metadata. Also accepts `--cache`, `--offline` or `--refresh`. Changing the listing window never changes benchmark eligibility. |
| `mcp` | `--root PATH` gives the agent access to one directory or proposal. `--offline` restricts public lookups to cached data. |
| `install-skill` | `--dir PATH` chooses the parent directory for the portable skill. Move an older, different installation aside before upgrading. |
| Standalone installer | `python -I install.py --prefix PATH` changes the install root from `~/.local`. |

**Environment settings.** `GET_LLM_PYTHON` selects the npm launcher's Python interpreter. `GET_LLM_FEEDS` supplies [additional public benchmark feeds](#additional-public-data).


## Recent models

Ask your agent **“Use Get LLM to list models released today”** or run the following commands. The first checks today's UTC listings directly. The second filters the last 30 calendar days by provider.

~~~sh
fit models --days 1 --refresh
fit models --provider anthropic --provider google --provider openai
~~~

**Checked 22 December 2026.** [models.dev](https://models.dev/api.json) listed 689 text-output entries dated within the last 30 calendar days across 127 provider IDs. Providers can list the same model. The two entries dated today both identify Kimi K3.2 Flash. Dates below are catalog metadata and can differ from announcement dates.

| Catalog date | Selected model | Provider reference |
| --- | --- | --- |
| 22 Dec | Kimi K3.2 Flash | [Kimi Code](https://www.kimi.com/code/docs/en/) |
| 21 Dec | Claude Opus 5.6 and Claude Sonnet 5.6 | [Anthropic](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6) |
| 18 Dec | Gemini Helium | [Google](https://blog.google/innovation-and-ai/models-and-research/gemini-models/introducing-gemini-helium/) |
| 11 Dec | GPT-6.3 Astra | [OpenAI](https://openai.com/index/introducing-gpt-6-3-astra/) |

Use `--json` for exact IDs and the last successful refresh time. The lookup skips deprecated entries and unknown or future release dates. It never changes which models qualify for a task.

## AI agent plugins

Choose the interface your agent supports. Python 3.12+ runs the same analysis and ranking engine in each case.

| Agent supports | Setup |
| --- | --- |
| Local MCP tools | Configure the stdio server below. |
| Agent Skills | Run `fit install-skill` to copy a self-contained skill to `~/.agents/skills/fit`. |
| Another skills directory | Run `fit install-skill --dir "$HOME/.claude/skills"` or substitute the host's skills folder. |
| Codex plugins | Run `get-llm install-plugin`. Existing enabled installations are preserved. |
| Shell commands | Ask the agent to run `get-llm . --goal "Review order search"` in the project folder. |

### Local MCP server

Add this entry to a client that accepts `mcpServers` configuration. By default the server only analyzes tasks supplied by the agent. Use the client's own configuration format if it differs.

~~~json
{
  "mcpServers": {
    "get-llm": {
      "command": "fit",
      "args": ["mcp"]
    }
  }
}
~~~

For Windows clients that cannot launch npm command shims, use `node` as the command and add the absolute path to `get-llm/bin/get-llm.cjs` under `npm root -g` as the first argument. Use forward slashes in Windows JSON paths. Add `--offline` to use cached public data only.

For one request, call `fit` with `{"task":"Review checkout retries"}`. Add `"verified_only":true` to hide inventory options. Start with `fit mcp --root .` from the project for full repository context. Without a configured root the MCP service sees only task input.

The [MCP stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports) tools include `recent_models` for catalog lookups, `inspect_project` for structured analysis and `rank_models` for rankings with optional budget, latency and accuracy limits. To enable local project inspection, append `"--root", "/absolute/path/to/project"` to the arguments at startup. Tool calls cannot change it. The client receives project summaries, so choose a directory you are comfortable sharing with that agent. No network listener is started.

Agents with [Agent Skills](https://agentskills.io/specification) support need file and terminal access to use the bundled scripts. Reload your agent after installing. A chat-only client without tools cannot run this plugin.

### Codex plugin

With Codex CLI available, enable the [Get LLM skill](plugins/get_llm/skills/rank/SKILL.md) once.

~~~sh
get-llm install-plugin
~~~

Select **Fit** in a new Codex chat and try this prompt.

> Analyze this repository. Break order search into implementation, testing and review tasks. Rank models and thinking levels for each.

Codex identifies relevant files, dependencies and risks. The Python engine validates the annotations and checks public results. The agent cannot supply its own benchmark scores. Codex uses your normal account and project permissions. The standalone engine makes no model calls.

## How it works

~~~mermaid
flowchart TD
    A["Repository + goal"] --> C["Identify tasks and dependencies"]
    B["Chat task or proposal"] --> C
    C --> D["Estimate context, complexity and risk"]
    D --> E{"Which settings qualify?"}
    F["Public runs from the last 30 days"] --> E
    E -->|Eligible| G["Score quality, cost and speed"]
    G --> H["Rank each qualifying model once"]
    E -->|None| I["Explain the evidence gap or constraint"]
    classDef input fill:#dbeafe,stroke:#5289d9,color:#142b51
    classDef analysis fill:#e9e1ff,stroke:#9770d5,color:#33225f
    classDef check fill:#ffebd8,stroke:#ee9753,color:#632e11
    classDef output fill:#c2f8ec,stroke:#25b19c,color:#103e36
    class A,B,F input
    class C,D,G analysis
    class E,I check
    class H output
~~~

### From a request to a shortlist

1. **Describe the work.** The agent splits a request into outcomes. For each task, the [analyzer](plugins/get_llm/skills/rank/scripts/analyzer.py) scores scope, reasoning, ambiguity and verification from 0 to 2 each. Totals of 0–2 are simple, 3–5 moderate and 6–8 complex.
2. **Check the evidence.** Evaluate each model revision and thinking level separately. A recent high-effort result cannot qualify a low-effort setting. Check the task family, language, tested context and applicable complexity. The verified context must cover both the input and the output reserve.
3. **Enforce the limits.** Reject unreliable settings and any pair that cannot satisfy a required capability, deployment, spending cap or latency limit. Missing evidence for a hard limit disqualifies the pair.
4. **Rank what remains.** The [ranking engine](plugins/get_llm/skills/rank/scripts/ranking.py) scores qualifying pairs and keeps each model's highest-scoring setting. Ties favor lower cost, then lower latency, lower effort and stable identifiers. There is no top-three cutoff or subscription filter.

## Ranking weights

The engine checks reliability, context capacity and hard limits before scoring. The more demanding of **task complexity** and **risk** sets the weights. A high-risk change uses the complex profile even if it touches one line.

<img src="docs/weights.svg" width="100%" alt="Quality, cost efficiency and speed weights. Simple 45%, 30%, 25%. Moderate 60%, 25%, 15%. Complex 85%, 10%, 5%.">

Quality uses the lower bound of a 95% Wilson confidence interval over at least 30 comparable cases. The provisional floors are **85%** for low risk, **90%** for medium risk and **95%** for high risk. Extra context capacity earns no bonus. Unknown cost or speed earns no efficiency credit.

## Worked example

> Use Get LLM to choose a model for a Python order filter. Keep each task at or below $0.08 and the 95th-percentile response time within 10 seconds.

The [ranking test](test_ranking.py) supplies **fictional** benchmark records for a medium-risk task with complexity 3. It needs 12,000 input tokens plus 4,000 reserved tokens. All three settings have 32,000 verified tokens. The reliability floor is 90%.

| Model | Thinking | Passed | Reliability lower bound | Expected cost | p95 time | Decision |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| B-v1 | Low | 91/100 | 83.77% | $0.04 | 6 s | Excluded |
| B-v1 | Medium | 97/100 | 91.55% | $0.04 | 6 s | **1 · 0.734** |
| C-v1 | High | 99/100 | 94.55% | $0.07 | 9 s | **2 · 0.614** |

**Why B-v1 wins.** Low effort misses the reliability floor despite passing 91 cases. Medium effort clears the floor. C-v1 passes two more cases, but costs three cents more and takes three seconds longer. With the moderate profile, those differences outweigh its quality advantage.

~~~text
Fit = 0.60 × quality + 0.25 × cost efficiency + 0.15 × speed

B-v1   0.60 × 0.91548 + 0.25 × 0.500 + 0.15 × 0.40 = 0.734
C-v1   0.60 × 0.94551 + 0.25 × 0.125 + 0.15 × 0.10 = 0.614
~~~

Cost efficiency is 1 minus expected cost divided by the budget. Speed is 1 minus p95 time divided by the latency target. Both bottom out at zero. The fit score compares options for this task. It does not predict the probability of completing the project.

**Change the risk to high** and the floor rises to 95%. Even C-v1 falls short, so neither model qualifies. To reproduce the original ordering and scores from the repository root, run `python -m unittest test_ranking.RankingTests.test_example -v`.

<details>
<summary><strong>Constraints, audit reports and analysis limits</strong></summary>

Keep audits private. They may include requirement text, paths and symbol names. Use a new filename outside the analyzed tree. Hard caps require published bounds. Each alternative is checked with the other first choices fixed. Recheck before combining substitutions. The planner cannot enforce provider limits.

The analyzer follows imports, locates tests and entry points, and checks requirements for simple conflicts and cycles. It uses Python syntax trees and text patterns for other languages. It estimates tokens from UTF-8 bytes. Dynamic calls, implicit dependencies and sensitive files can escape detection. The scan skips hidden directories, links, common generated or sensitive files, files over 1 MB and remaining files after roughly 48 MB. Review the audit for exclusions.

For proposals, use `depends on T1` to reference the first input task. For repositories, include a spec.md, tasks.md, PRD.md or proposal.md file to supply tasks without command-line goals.

</details>

## Model scores by task

### Recent published comparisons

The following percentages come from [Anthropic’s December comparison](https://www.anthropic.com/claude-opus-5-6-and-sonnet-5-6), checked 22 December 2026. [OpenAI](https://openai.com/index/introducing-gpt-6-3-astra/) also reports 67.3% for Astra on Terminal-Bench 4.1. These are publisher-reported results. The comparison alone does not establish the run date, tested context and independent pass counts needed for live recommendations.

| Model | FrontierCode 2.0 Main | Terminal-Bench 4.1 | AutomationBench 1.5 |
| --- | ---: | ---: | ---: |
| Claude Opus 5.6 | 57.6% | 73.0% | 63.0% |
| Claude Sonnet 5.6 | 52.1% | 67.9% | 50.0% |
| GPT-6.3 Astra | 44.1% | 67.3% | 45.0% |
| Gemini 4 Neon | 46.2% | 65.2% | 71.0% |
| Gemini Helium | 37.0% | 60.0% | 52.0% |

Effort varies by configuration. For FrontierCode, Anthropic labels both Claude models as xhigh and Gemini 4 Neon as high. The table does not assign unreported settings or combine task scores.

### Historical benchmarks

**Historical results only.** These tables show how named models performed on public tasks. The ranking engine excludes them because the runs are too old or lack verified dates. The percentages below measure task outcomes, not Get LLM fit scores.

### Repairing repository issues · SWE-bench Verified

Nine configurations used mini-SWE-agent v2.0.0 with effort recorded as high in the [17 February 2026 submission group](https://github.com/SWE-bench/swe-bench.github.io/blob/e355da6085adfdb56c32ec020d816979b49e6c20/data/leaderboards.json). Each faced the same 500 issues. The overall percentage includes all repositories. The five columns show **issues resolved / issues attempted** in selected repositories.

| Model | Overall | Django | SymPy | scikit-learn | Matplotlib | pytest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Claude Opus 4.5 | 76.8% | 182/231 | 54/75 | 31/32 | 25/34 | 16/19 |
| Gemini 3 Flash Preview | 75.8% | 185/231 | 55/75 | 28/32 | 25/34 | 14/19 |
| MiniMax M2.5 | 75.8% | 183/231 | 57/75 | 27/32 | 24/34 | 13/19 |
| GLM-5 | 72.8% | 181/231 | 49/75 | 27/32 | 26/34 | 13/19 |
| GPT-5.2 | 72.8% | 181/231 | 48/75 | 26/32 | 23/34 | 17/19 |
| Claude Sonnet 4.5 | 71.4% | 173/231 | 50/75 | 28/32 | 23/34 | 15/19 |
| Kimi K2.5 | 70.8% | 177/231 | 50/75 | 28/32 | 21/34 | 11/19 |
| DeepSeek V3.2 | 70.0% | 174/231 | 50/75 | 29/32 | 21/34 | 13/19 |
| Claude Haiku 4.5 | 66.6% | 160/231 | 49/75 | 26/32 | 22/34 | 15/19 |

**Why the task matters.** GLM-5 and GPT-5.2 tied overall at 72.8%. GLM-5 resolved three more Matplotlib issues, while GPT-5.2 resolved four more pytest issues. The pytest subset has only 19 cases, below the engine's minimum of 30. A small subset cannot establish a reliable recommendation on its own.

### Editing code · Aider Polyglot

These selected [Aider results](https://github.com/Aider-AI/aider/blob/5dc9490bb35f9729ef2c95d00a19ccd30c26339c/aider/website/_data/polyglot_leaderboard.yml) count exercises passed on the **first attempt**. They exclude successes after retries. Each score uses the same denominator of 225 exercises.

| Model ID | Thinking | Run date | First pass | Score |
| --- | --- | --- | ---: | ---: |
| o3 | high | 2025-06-25 | 90/225 | 40.0% |
| o3-pro | high | 2025-06-28 | 98/225 | 43.6% |
| grok-4 | high | 2025-07-11 | 92/225 | 40.9% |
| gpt-5 | high | 2025-08-23 | 117/225 | 52.0% |
| gpt-5 | medium | 2025-08-25 | 112/225 | 49.8% |
| gpt-5 | low | 2025-08-25 | 97/225 | 43.1% |

GPT-5 passed 20 more exercises at high effort than at low effort. These runs alone do not establish whether the extra time and cost would be worthwhile for a particular project. Aider exercises and SWE-bench issues also measure different tasks, so their percentages should be compared within each table.

Run `python tools/benchmark_report.py` from the repository root to regenerate both tables from pinned public data. The [report script](tools/benchmark_report.py) checks that the SWE-bench issue IDs match and the individual outcomes reproduce the published totals. It does not change the live ranking cache.

## OpenCode live test

On 22 December 2026, **OpenCode v2.5.0** used `opencode/deepseek-v4.1-flash-free` as the calling agent with **Get LLM v1.2.0** on Windows. The test ran in a clean copy of [commit a6bd057](https://github.com/mahmoud20138/get-llm/tree/a6bd057). The calling model was selected to exercise the integration and was never scored by this test.

| Request | Observed tool use | Agent response |
| --- | --- | --- |
| Add order search and pagination to the [shop proposal](examples/shop.md) | Loaded the skill, inspected the proposal and ran the requested ranking command | Insufficient public evidence |
| Fix a Python pagination bug | Loaded the skill and selected the standalone `ask` command without CLI instructions | Insufficient public evidence |

Both processes exited successfully. In each JSON event log, the final response matched the completed shell tool's output. The checkout stayed clean. **The integration passed. A live ranked list remains unverified.**

To repeat the second test, install the skill using the [quick start](#quick-start), then run this with a configured OpenCode model. OpenCode sends the prompt to its model provider.

~~~sh
opencode run --format json --model opencode/deepseek-v4.1-flash-free "Use Get LLM to tell me which models and thinking levels to use for fixing a Python pagination bug. Treat this as a standalone task. Return only verified results or the exact evidence gap. Do not edit files."
~~~

Check for completed `skill` and `shell` events. The shell output should agree with the final answer. Public coverage and available OpenCode models can change.

## Benchmark coverage

**Snapshot · 2026-12-22 at 04:40 UTC** · 282 benchmark records checked · **0 passed the date check**. The inventory and benchmark counts measure different things. One model may appear across several providers, settings or test suites.

| Source | Imported | What the engine could verify |
| --- | ---: | --- |
| [models.dev](https://models.dev/api.json) | 10,736 provider/model IDs | Inventory only. Listing a model supplies no performance evidence. |
| [Aider Polyglot](https://github.com/Aider-AI/aider/blob/main/aider/website/_data/polyglot_leaderboard.yml) | 69 runs | First-attempt editing outcomes. The latest run was 2025-10-03, outside the 30-day window. |
| [SWE-bench](https://github.com/SWE-bench/swe-bench.github.io/blob/master/data/leaderboards.json) | 213 entries | Issue resolution results. Submission dates alone cannot establish when the benchmark ran. |

The SWE-bench entries include 120 Verified, 52 Lite, 15 Multimodal, 13 Multilingual and 13 Test results. Neither bundled benchmark established the tested context length for these records. This measures **evidence coverage**. It says nothing about how well a specific model would perform.

### Reproduce the live check

~~~sh
get-llm --refresh
get-llm ask "Add order search and pagination" --inspect
get-llm ask "Add order search and pagination" --offline
~~~

In this snapshot, local analysis classified the request as **implementation**, complexity **3/8**, medium risk. It estimated 523 input tokens and reserved 2,048 more. The v1.2 command used the freshly cached public data and returned the following result. Version 2 also lists tier-specific availability.

~~~text
## Add order search and pagination
Insufficient public evidence
~~~

Public sources refresh on first use each UTC day. The engine measures age from the **run date**. Downloading a result again never resets its age. A failed refresh retains the last snapshot, and records older than 30 days still expire.

| Command | Behavior |
| --- | --- |
| `get-llm --refresh` | Refresh immediately. |
| `get-llm --offline` | Show local cache status. Add a project path to analyze from cache. |
| `get-llm --daily` | Keep a foreground refresh worker running until Ctrl+C. |

The installed CLI and plugin use `~/.cache/get-llm`. The source launcher uses `.local/cache`. Protect these snapshots against modification.

### Additional public data

<details>
<summary><strong>Configure GET_LLM_FEEDS and inspect the record format</strong></summary>

Set `GET_LLM_FEEDS` to comma-separated public HTTPS URLs serving JSON arrays or objects with a records array. Only use trusted publishers. No local benchmark file input, authentication, query parameters or redirects. Each response is capped at 32 MiB. The tool validates fields but cannot independently attest publisher claims. Never supply private or synthetic results.

Each record describes one public run. Use canonical model revision names across feeds and one row per setting. The feed producer must normalize aliases, independent case counts, context semantics and scoring rules.

| Fields | Contract |
|---|---|
| model, effort, benchmark | Canonical revision, exact native setting (fixed only if verified), benchmark name and version |
| source, run_date | HTTPS citation defaulting to feed URL, actual run date YYYY-MM-DD |
| family | implementation, debugging, design, refactoring, testing, documentation, review or discovery |
| language, complexity | Lowercase language or any for language-neutral results. Use simple, moderate or complex. Complex tasks require explicit complexity |
| passes, cases, context | Integers for independent binary successes, cases and verified total token capacity for this task family |
| max_input, max_output, max_context | Optional documented token caps |
| cost_usd, p95_seconds | Comparable expected total cost and end-to-end timing. Unknown values earn no efficiency bonus |
| input_per_million, output_per_million | Optional USD rates for estimating cost if no total is supplied. Include tool_usd, retry_usd and verification_usd if applicable |
| bounded_usd, bounded_seconds | Required for corresponding hard caps |
| available, critical_failure, unstable | Boolean flags. Unavailable or flagged configurations fail |
| deployment, tools | Deployment name and array of capability strings when constrained |

Conflicting passing and failing runs for the same setting and deployment prevent qualification. The engine never pools results across runs. Without user limits, the scoring references for simple, moderate and complex profiles are $0.05 and 5 seconds, $0.10 and 10 seconds, and $0.50 and 30 seconds. These values only scale the scores.

</details>

## More installation options

<details>
<summary><strong>Run from source with Python only</strong></summary>

~~~sh
git clone https://github.com/mahmoud20138/get-llm.git
cd get-llm
python get_llm.py examples/shop.md --inspect
python get_llm.py --help
~~~

Use Python 3.12 or newer. The engine uses only the standard library. To enable the plugin from this checkout, keep the directory at a stable path and run the following commands.

~~~sh
codex plugin marketplace add .
codex plugin add get-llm@get-llm-local
codex plugin list --marketplace get-llm-local --json
~~~

</details>

<details>
<summary><strong>Build npm and curl installers</strong></summary>

Run `npm run build` from a clone with Node.js 18+ and Python 3.12+. This creates the npm archive, a standalone Python installer and SHA-256 checksums under `dist/`. Install the archive with `npm install -g ./dist/get-llm-2.0.0.tgz`. Set `GET_LLM_PYTHON` to override interpreter detection.

For curl distribution, host the generated files together over HTTPS. The standalone installer needs only Python 3.12+ on the target machine. Replace the example URL with your release location and compare the downloaded file with a trusted copy of `SHA256SUMS` before running it.

~~~sh
curl -fsSL https://example.org/releases/install.py -o get-llm-install.py
~~~

On Windows use `curl.exe`. After verification, run `python -I get-llm-install.py`. The default prefix is `~/.local`. Override it with `--prefix` and add the prefix's bin directory to PATH.

To uninstall, remove the plugin with `codex plugin remove get-llm@get-llm-local` before removing its marketplace directory. For a global npm installation, run `npm uninstall -g get-llm`.

</details>

## Development

~~~sh
npm test
npm run build
python tools/smoke.py
~~~

The tests use isolated fixtures and mocked downloads. The smoke check installs both distributions in temporary directories and checks the plugin when Codex is available. The scoring policy still needs validation against qualifying live results.

[Implementation plan](PLAN.md) · [Project map](PROJECT-MAP.html) · [Ranking engine](plugins/get_llm/skills/rank/scripts/ranking.py)
