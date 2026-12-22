# get_llm

## Install

Both methods require Python 3.12 or newer. Choose one. No model keys, paid calls or background services are installed. The package has no npm dependencies. The project has not been published to npm or a public download host.

### npm (Node.js 18+)

From the repository root, install the packaged release. To build the archive from a fresh clone, run `npm run build` first.

~~~sh
npm install -g ./dist/get-llm-1.0.0.tgz
get-llm --version
get-llm --help
~~~

For local development, `npm install -g .` links to this checkout. For a project-only installation, use `npm install /absolute/path/to/get-llm-1.0.0.tgz` and invoke the project binary with `npx --no-install get-llm --help`. The launcher discovers Python automatically. Override with GET_LLM_PYTHON if needed. Remove a global installation with `npm uninstall -g get-llm`.

### curl (no Node.js required)

The standalone installer contains the engine and plugin. From this checkout on Windows PowerShell, copy the release with curl, verify its digest and install it under your user profile.

~~~powershell
$url = ([uri](Resolve-Path ./dist/install.py).Path).AbsoluteUri
$out = Join-Path $env:TEMP 'get-llm-install.py'
curl.exe -fsSL $url -o $out
if ($LASTEXITCODE -ne 0) { throw 'Download failed' }
$expected = ((Select-String '  install.py$' ./dist/SHA256SUMS).Line -split ' ')[0]
if ((Get-FileHash $out).Hash -ne $expected) { throw 'Invalid installer' }
python -I $out
& "$HOME/.local/bin/get-llm.cmd" --version
~~~

On macOS or Linux with Python 3.12+, run these commands from the repository root.

~~~sh
curl -fsSL "file://$(pwd)/dist/install.py" -o ./get-llm-install.py &&
python3 -I ./get-llm-install.py &&
"$HOME/.local/bin/get-llm" --version
~~~

For HTTP distribution, host the files in dist together over HTTPS, replace the file URL with the hosted install.py URL and verify the SHA-256 digest against a trusted release copy. Use --prefix to choose a different installation directory. Add its bin folder to PATH. Standalone files live under PREFIX/lib/get-llm/VERSION with a launcher in PREFIX/bin.

### Enable the Codex skill

After either installation, run `get-llm install-plugin` once with Codex CLI available. Skip this if Get LLM is already enabled. Keep the installation in place while it serves as the plugin marketplace. For maintainers, `npm test` runs the engine tests and `python tools/smoke.py` verifies both installers after a build.

## Codex plugin

Open a project in a new Codex chat, select **Get LLM** from the plugin picker and ask “Analyze this repository and rank models for implementing order search and its tests.” For a proposed project, attach a Markdown specification or describe the goal.

The [rank skill](plugins/get_llm/skills/rank/SKILL.md) uses the current Codex agent to inspect relevant code, break down work and identify dependencies, risks and evidence. The bundled Python engine validates these annotations and ranks models. It rejects agent-supplied benchmark data. The engine never calls a model. The Codex session itself uses your normal account and project permissions.

To install on another computer with Codex CLI and Python 3.12+, run these commands from the cloned repository. Keep the clone at a stable path.

~~~powershell
codex plugin marketplace add .
codex plugin add get-llm@get-llm-local
codex plugin list --marketplace get-llm-local --json
~~~

The plugin keeps its public snapshots in ~/.cache/get-llm. The standalone launcher uses .local/cache beside this README. Both use the same engine. For a local-only task summary, run `python get_llm.py examples/shop.md --inspect`. To remove the plugin, run `codex plugin remove get-llm@get-llm-local`.

## Standalone use

A local, read-only Python 3.12+ command-line tool. It analyzes a repository or proposal, then ranks every qualifying model once per task. The result shows only rank, model and reasoning level. No model calls, API keys, paid testing or package installation are required.

## Start here

From this directory in PowerShell, try the supplied proposal or analyze a codebase with a concrete goal.

~~~powershell
python get_llm.py examples/shop.md
python get_llm.py . --goal "Fix context sizing in analyzer.py"
python get_llm.py examples/shop.md --offline --audit .local/shop-audit.json
python get_llm.py --help
~~~

Use a new filename for each audit. A report can contain private requirement text, paths and symbol names. Keep it local and outside the analyzed tree or in a hidden directory. No repository data is included in public requests. The tool reads project files without importing them or running their tests. Use the tool from its own trusted directory.

**Current coverage.** The first live snapshot on 2026-12-22 contained 69 Aider records outside the window and 213 SWE-bench records with submission dates but no verified run dates. Neither adapter establishes tested context length from those rows. Both sample analyses correctly yielded “Insufficient public evidence.” The bundled sources alone cannot produce verified rankings with those fields missing. A public feed with adequate evidence is needed. Catalog counts are provider IDs, not distinct verified models. Test examples are fictional and are never used as live results.

## Inputs

- Pass a UTF-8 Markdown or text file with one task per bullet and indented acceptance conditions. See [the example](examples/shop.md). Use “depends on T1” for a prerequisite, counting from one in input order.
- For a repository, repeat --goal for individual outcomes. Alternatively include spec.md, tasks.md, PRD.md or proposal.md inside the tree. Without intent the tool requests clarification.
- Optional constraints include --accuracy 0.9, --budget 0.08 (USD per task), --latency 10 (p95 seconds), --total 1.50 and --deadline 90 (bounded seconds for serial execution). Repeat --tools, --allowed and --deployments to supply required capabilities, allowed models and permitted deployments. Personal subscriptions are ignored.
- Hard spending limits require published cost bounds. The serial project planner chooses a jointly feasible set of first choices over covered tasks. Each alternative must fit with the other first choices fixed. Recheck before combining alternatives. The exact search can be expensive for many tasks with two aggregate limits. An advisory tool cannot enforce a provider timeout or spending cap.

The analyzer indexes supported source files, import links, direct callers by import, tests, entry points, requirement references, missing dependencies and simple conflicts. It estimates context using UTF-8 bytes and reserves space for output. Python uses syntax trees. Other languages use text patterns. Static analysis can miss dynamic dispatch, implicit dependencies, complex conflicts and sensitive files. The scan skips hidden directories, links, common generated or sensitive files, files over 1 MB and remaining files after approximately 48 MB. Review the JSON audit for exclusions. There is no runtime tracing, Git history analysis, exact model tokenizer or automatic restructuring of oversized work.

## Public evidence

The first invocation each UTC day checks [models.dev](https://models.dev/api.json), [Aider](https://github.com/Aider-AI/aider/blob/main/aider/website/_data/polyglot_leaderboard.yml) and [SWE-bench](https://github.com/SWE-bench/swe-bench.github.io/blob/master/data/leaderboards.json). Only the inventory comes from models.dev. Run the following commands separately.

~~~powershell
python get_llm.py --refresh
python get_llm.py --offline
python get_llm.py --daily
~~~

The first forces a refresh. The second displays cache status without a network call. The last keeps a foreground worker open until Ctrl+C. No scheduled service is installed. Failures retain the previous snapshot, but the 30-day age check always uses the run date against today's UTC date. Protect the local cache against modification.

### Additional public data

Set GET_LLM_FEEDS to comma-separated public HTTPS URLs serving JSON arrays or objects with a records array. Only use trusted publishers. No local benchmark file input, authentication, query parameters or redirects. Each response is capped at 32 MiB. The tool validates fields but cannot independently attest publisher claims. Never supply private or synthetic results.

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

The application does not convert arbitrary leaderboard percentages into pass counts. It requires 30 comparable cases and uses a 95% Wilson lower bound with provisional low, medium and high risk floors of 85%, 90% and 95%. Conflicting qualifying and failing runs for the same setting and deployment cause abstention. Compatible results are never pooled. The more demanding risk or complexity profile sets weights for quality, cost efficiency and speed. Defaults for scoring without user caps are $0.05/5s, $0.10/10s and $0.50/30s. These are scaling references, not enforced budgets. See [the design](PLAN.md) for weights and examples.

## Verification

~~~powershell
python -m unittest discover -v
~~~

Tests use isolated fixtures and mocked downloads. The audit includes the source snapshot, zero-based record indices for rejections, weights, scores, comparison baselines, coverage and serial estimates for covered tasks. A source outage, unsupported family or lack of comparable evidence can leave the list empty. Successful parsing is not evidence of real-world ranking accuracy. The current policy has not been calibrated against a qualifying live cohort.
