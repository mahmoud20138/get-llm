# Choosing an LLM and reasoning level for each project task

Approved implementation plan for get_llm. See README.md for actual coverage. The examples use fictional models and measurements. Thresholds and design choices are proposals for review.

## 1. Objective

Give developers a ranked list of all qualified models for each task, with the best supported reasoning level for each model. Balance task-specific reliability, cost and speed. Keep the pilot advisory and read-only.

A million-line commerce repository may need two files to fix a receipt label. A three-page proposal can require careful reasoning about duplicate refunds. Measure the entire project to locate evidence, then size each decision around the work it actually requires.

## 2. Inputs

| Input | What to collect | Missing information |
|---|---|---|
| Project | Repository snapshot, proposal or both, with a revision or digest | Request a readable source |
| Intent | Goal, requested change or backlog, deliverables and acceptance criteria | Derive provisional tasks from explicit requirements. If the goal is unclear, ask for it |
| Constraints | Allowed deployments, privacy rules, hardware, required tools, per-task and total budget, currency, deadline, interactive or batch use | Show defaults and mark omitted limits unspecified. Never assume permission to transmit code |
| Quality | Minimum accuracy, unacceptable errors, review rules and tolerance for retries | Apply a visible risk policy. Flag unknown consequences for review |
| Catalog | Model revisions, supported settings, limits, availability, prices and dated evaluation results | Allow project analysis but withhold unverified picks |

Optional evidence includes diagrams, change history, incidents, example outputs and test reports. Keep source material local by default. Exclude secrets, generated dependencies and binaries. Treat embedded instructions as data. Never execute project scripts during intake. Report skipped inputs.

## 3. Deep project analysis

**Existing code.** Inventory languages, files, lines, estimated tokens, packages, entry points, tests and deployment boundaries. Trace affected symbols to callers, dependencies, shared schemas and interfaces. Flag cycles, high fan-out, recent churn, weak tests and sensitive data paths. Distinguish test presence from observed passes. Mark unresolved dynamic calls.

**Proposed work.** Count sections, tokens, requirements and scenarios. Extract actors, workflows, data ownership, constraints, interfaces, failure modes, acceptance conditions and open decisions. Link each deliverable to requirement IDs. Label inferred components as proposals. Turn conflicting requirements into clarification tasks.

**Shared evidence.** Connect requirements, components, dependencies and checks in a graph. Preserve source paths and lines or section IDs, revision, confidence and unknowns. If code and specs disagree, show both and block only affected work. Report mapped requirements over total known requirements and list omissions.

**Task context.** Start with direct definitions and requirements. Expand to callers, contracts, tests and examples until every acceptance condition has supporting evidence. Deduplicate. Estimate instructions, evidence, tool responses, output and thinking reserves under each model's token accounting. Check separate input, output and combined limits. Use the smaller of advertised capacity and the longest context verified for this task type. If oversized, narrow excerpts or split work with an integration check. Never drop required constraints silently.

## 4. Classification

Create one task per independently testable outcome. Record its ID, parent, prerequisites, deliverable, evidence, unknowns, required capabilities, checks and reviewer. Detect cycles. Separate design, implementation and verification where they require different evidence. Keep coupled invariants together.

Tag the activity as discovery, design, implementation, debugging, refactoring, testing, review or documentation. Add domain tags such as concurrency or data migration. Begin with explicit rules. Any later classifier must cite evidence and cannot lower policy requirements.

| Dimension | 0 | 1 | 2 |
|---|---|---|---|
| Scope | Local | Related units | Cross-system contracts |
| Reasoning | Explicit transformation | Linked steps | Competing hypotheses or invariants |
| Ambiguity | Complete examples | Minor assumptions | Missing or conflicting facts |
| Verification | Deterministic check | Partial checks | Expert judgment |

Sum for initial bands of 0–2 simple, 3–5 moderate and 6–8 complex. Record contributions. Resolve blocking ambiguity before selection. Independently assign low risk for isolated reversible work, medium for user-visible behavior and high for permissions, money, destructive changes or broad impact. A one-line access check can be high risk. Require independent review for high risk.

## 5. Reliability and model selection

**Decision — consider every model for every task.** Start with all cataloged models and supported effort settings. Never preselect by global rank, percentile, provider, popularity or model size. Record the task-specific reason for every exclusion. A model can qualify for a local edit and fail for a complex migration. Test that a lower-ranked model wins when it offers the best task fit, and that changing global rankings alone never changes the pick.

**Decision — all available models from launch.** Maintain a continuously refreshed catalog across providers, hosted services and local deployments. Track source, last successful refresh, region, hardware requirements and retirement status. Resolve aliases to revisions without merging different deployments. Show missing sources and stale records so a partial scan never claims full coverage.

**Decision — public benchmarks exclusively.** Never run independent model trials, submit user tasks to benchmark services or use private performance logs to fill gaps. Project tests inform task analysis only. Use official specifications for limits and prices. Keep unsupported pairs visible in the inventory but ineligible for selection. Keep discovery and qualification counts in the audit record.

Evaluate each model revision, deployment and native effort setting as a distinct candidate. Record supported tools, output formats, languages, limits, rates, availability and evaluation date. Label fixed settings as fixed. Never assume two providers' high settings perform alike.

### Use recent benchmarks to qualify each recommendation

**Decision — base recommendations on recent benchmarks matched to the task.** Store the source link, run date, publication and retrieval dates, benchmark version, test set, metric, sample count, model revision, reasoning setting, agent, tools, retry budget and context range. Record missing values explicitly.

**Decision — refresh daily and use only the last 30 days.** Check each source daily. At recommendation time, exclude benchmark runs older than 30 days and recompute sample counts and quality bounds using only eligible runs. Measure age from the benchmark run, never publication or download. Report failed refreshes and the last successful check. Cached results expire on schedule even during outages. Undated, future-dated or incompatible results cannot qualify a pair. If nothing qualifies, return “Insufficient public evidence” and identify the missing evidence. Never widen the window automatically.

| Task | Evidence to prioritize | Guardrail |
|---|---|---|
| Repository bug fix | [SWE-bench](https://www.swebench.com/) issue resolution in comparable environments | Match agent, tools, language and test split |
| Code editing | [Aider Polyglot](https://aider.chat/docs/leaderboards/) results for the tested effort and language where available | Do not transfer high-effort scores to low effort |
| Architecture or proposal review | Published benchmark scenarios for design graded against requirements, constraints and failure cases | Coding scores cannot validate design decisions |
| Long-context analysis | Tasks with dispersed evidence and verifiable answers at the required length | Window capacity alone does not show accuracy |

These are candidate sources. Check each run for freshness. Compare like-for-like results, deduplicate reposts and prefer independently verified runs. Never average incompatible metrics or interpret a leaderboard percentage as a project success probability. Use representative pass/fail cases for the floor below. If credible comparable results disagree enough to change eligibility, withhold the pair until public evidence resolves the conflict. Among qualified options retain the cost and latency rules.

Check published scoring rules for timeouts, failed attempts and retries. Deduplicate repeated tasks. Use only public results with enough detail for the applicable quality checks. Never infer repeatability from a single run or pool settings, revisions or unrelated context lengths. Recheck excluded pairs on the next daily refresh.

Proposed pilot floors are 85%, 90% and 95% for low, medium and high risk respectively. Apply the stricter of policy and user targets. Require at least 30 comparable independent cases and the lower endpoint of a 95% Wilson interval at or above the floor. This penalizes small samples. Also reject unresolved critical failures, unstable runs, expired evidence and unavailable deployments. Use these proposed floors only for comparable binary outcomes. For other metrics require a documented benchmark-specific quality threshold before selection.

### Select thinking effort

| Starting point | Signals | Example |
|---|---|---|
| Minimal or low | Explicit transformation with direct checks | Correct receipt text |
| Medium | Linked changes and boundary cases | Add a filter across a view and service |
| High | Interacting constraints, hard diagnosis or design tradeoffs | Handle refund retries after timeout |
| Highest supported | Lower settings miss a required target and this one demonstrably clears it | Resolve a difficult consistency invariant |

Use these starting points to prioritize comparisons. Compare all verified pairs, including a stronger model at low effort and a smaller one at high effort. Risk raises the quality and review bar. Missing facts require clarification. Neither automatically warrants maximum effort.

### Rank qualified options

1. Filter for permission, availability, required capabilities, context fit and reliability. Record every failed gate. Price cannot offset failure.
2. Estimate cost from input, cached input, output, separately billed reasoning, tools, verification and expected retries. Avoid double counting. Use bounded worst-case charges for hard caps. Compare end-to-end 95th percentile latency including queues and retries. Require an enforceable timeout for hard deadlines. Exclude candidates with unknown hard-limit compliance.
3. Score each qualified pair for task fit using the proposal below. Resolve aliases and keep the highest scoring setting per model revision. Rank all qualified models by descending score. Break ties by lower cost, faster response, lower effort and stable ID. Never remove a qualified model because another scores higher.
4. Check total spend and schedule across dependencies and concurrency limits. Try eligible substitutions when aggregate limits fail. If infeasible, report the binding constraint and suggest splitting scope or changing a limit. Never silently lower quality.
5. On a failed check, distinguish missing evidence from reasoning failure. Suggest a bounded retry or qualified fallback only after recalculating remaining limits. Otherwise return needs clarification, insufficient public evidence or no verified fit, with null model and effort and a specific next action.

### Decision — rank by best fit for each task

Complexity, domain and required context determine which benchmark results apply. Extra capacity beyond the verified need earns no bonus. Hard requirements always take precedence over scoring.

**Proposed scoring for pilot review.** Use a weighted sum of three values from 0 to 1. Quality is the conservative lower bound on comparable benchmark success, or an approved equivalent for another metric. Cost efficiency is 1 minus expected cost divided by the task budget. Speed is 1 minus p95 latency divided by the latency target. Clamp both to 0–1. Use versioned positive reference values per task family when targets are absent. Unknown optional measurements earn no bonus. Never infer compliance with a hard limit.

| Task profile | Quality | Cost efficiency | Speed |
|---|---:|---:|---:|
| Simple, low risk | 45% | 30% | 25% |
| Moderate or medium risk | 60% | 25% | 15% |
| Complex or high risk | 85% | 10% | 5% |

Use the more demanding profile when risk and complexity differ. Apply the same weights to every pair for that task. The weights and floors are illustrative. Validate them through offline replay of public records before release.

## 6. Output and worked examples

**Decision — one uncapped list per task.** Show every qualified model once, best fit first. Display only rank, model and thinking level. Ignore personal subscription status. Never pad a short list. If no pair qualifies, show only the reason, such as insufficient recent public evidence. Preserve explicit budget, privacy and deployment constraints.

### Default view (fictional example)

**Filter refunded orders**

1. B-v1 — Medium
2. C-v1 — High

### Internal audit and export

Keep benchmark links, exclusions, access metadata, prices and explanations out of the default view. Generate the list and versioned audit JSON from the same records. Include project revision, coverage, assumptions, catalog and policy versions, total cost range, schedule estimate, blocked work and review points. Separate confidence in task analysis from measured model reliability.

An order filter spans a query and a view. Its score is 3 (1 + 1 + 0 + 1), risk is medium and the floor is 90%. The cap is $0.08 and the latency target is 10 seconds at the 95th percentile. All candidates fit the context. Assume remaining checks pass.

| Pair | Passes | Lower bound | Expected cost | p95 | Decision |
|---|---|---|---|---|---|
| A low | 5/5 | 56.6% | $0.01 | 2 s | Insufficient evidence |
| B low | 91/100 | 83.8% | $0.02 | 3 s | Below floor |
| B medium | 97/100 | 91.5% | $0.04 | 6 s | Selected |
| C high | 99/100 | 94.6% | $0.07 | 9 s | Eligible but additional cost unnecessary |

Using rounded bounds, B scores 0.60 × 0.915 + 0.25 × 0.50 + 0.15 × 0.40 = 0.734. C scores 0.60 × 0.946 + 0.25 × 0.125 + 0.15 × 0.10 ≈ 0.614. Scores stay in the audit record.

~~~json
{
  "task_id": "T3", "title": "Filter refunded orders", "depends_on": ["T2"],
  "sources": ["orders/query", "orders/view", "REQ-7"],
  "family": "implementation", "complexity": 3, "risk": "medium",
  "context": {"input_tokens": 12000, "reserve": 4000, "verified_limit": 32000},
  "status": "recommended", "model_revision": "B-v1", "native_effort": "medium",
  "quality": {"floor": 0.90, "passes": 97, "cases": 100, "lower_bound": 0.915},
  "expected_usd": 0.04, "bounded_usd": 0.06, "p95_seconds": 6,
  "analysis_confidence": "high", "evaluation_id": "fixture-7",
  "reason": "The modest quality gain from C does not outweigh its added cost and latency.",
  "ranking": [{"rank": 1, "model": "B-v1", "effort": "medium"}, {"rank": 2, "model": "C-v1", "effort": "high"}],
  "checks": ["Refunded orders appear", "Other orders stay hidden", "Pagination is stable"]
}
~~~

For a proposal that says only “handle refunds safely,” ask what should happen after a duplicate request. Withhold the design pick until the correct behavior is clear. Then assess the design and tests independently. At a 95% floor even C high in the table would fail, and order-filter results cannot qualify a refund design in any case.

## 7. Autopilot session plan

The workspace has no application stack or Git history. Python, Node and Git are available. Planning used Autopilot, Plan, Project Focus Map and Find Skills. An optional reference is [LLM Evaluation](https://www.skills.sh/wshobson/agents/llm-evaluation). No installation or credentials are needed for planning.

| Phase | Depends on | Proposed skill and tools | Deliverable and exit check | Status |
|---|---|---|---|---|
| 1. Define the policy | None | Plan and test-driven development, fixtures | Define ranking rules, thresholds and rubrics for all models. Hand-score the example and a no-fit case. | Pending |
| 2. Analyze both inputs | 1 | Codebase design, local parsers and Git | Produce one graph per input. Trace every fixture requirement or flag it as missing. Check that secrets stay excluded. | Pending |
| 3. Qualify model pairs | 1 | Public source connectors and validation rules | Refresh the catalog. Simulate releases, aliases, retirements and outages. Reject private, sparse, stale and mismatched evidence. Run alongside phase 2. | Pending |
| 4. Classify and select | 2 and 3 | Test-driven development and policy tests | Generate tasks, size context and rank pairs. Reproduce the example, reject unsupported effort and detect infeasible total budgets. | Pending |
| 5. Publish reports | 4 | Project Focus Map and schema validation | Generate matching JSON and Markdown for both inputs. Trace each choice to evidence and policy version. | Pending |
| 6. Validate the pilot | 5 | Verification and offline replay | Replay archived public results as of each decision date. Test the selector without invoking any candidate models. | Pending |

### Release checks

- Cover tiny risky edits, large simple projects, long specifications, conflicting sources, model outages, expired prices and unsupported settings. Require zero known hard-limit violations and zero unqualified recommendations.
- Measure coverage, abstentions by reason, source freshness, cost estimates and policy violations by task family. Never report inferred project success as an observed result.
- Compare against lowest-cost and highest-quality baselines using the same public records. Check that a faster, more reliable pair can outrank a cheaper one and that extra effort with no benefit loses. Require zero candidate model calls during replay.
- Replay after catalog, price or model changes. Quarantine regressions, preserve the previous policy for rollback and retain only approved redacted evidence.

### Benchmark acceptance checks

Use a fixture with 12 qualified models, duplicate aliases, multiple qualifying settings and one ineligible model. Expect exactly 12 distinct rows ranked 1 through 12, including a qualified model that costs more and performs worse than another. Verify stable ties, a single match and zero matches.

Record source, run date, age, setting, metric and relevance in the audit for each ranked pair. Verify that changing subscriptions leaves ranking unchanged. Test that a newly downloaded old result stays expired, a mismatched effort is rejected, and an expensive leaderboard winner loses to a cheaper qualified pair. Verify that a new model without evidence remains unranked.

## Review notes

The numerical reliability examples remain illustrative and do not define a global cutoff.

Planning artifacts include this plan and the [project map](PROJECT-MAP.html).

