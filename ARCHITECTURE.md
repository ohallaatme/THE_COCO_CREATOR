# Architecture — "Geppetto" (THE_COCO_CREATOR)

This document is the single top-level architecture reference: the components
of the multi-agent pipeline framework, how they fit together, and — for each
one — the open standard or industry practice it implements or tracks. It
sits above [`docs/DESIGN.md`](docs/DESIGN.md) (the design rationale and the
math), [`docs/GUIDE.md`](docs/GUIDE.md) (the file-by-file deep dive), and
[`docs/ALGORITHMS.md`](docs/ALGORITHMS.md) (the mathematical lineage and
experiment ledger) — those three stay the sources of truth for detail; this
document is the map that shows where each piece sits and what it is
accountable to outside this repository.

## How this document is organized

Software architecture has its own open documentation conventions, and this
file follows two of them rather than inventing a third:

- **The C4 model** (C4 = Context, Containers, Components, Code — a
  lightweight, widely adopted notation for describing software architecture
  at four zoom levels, created by Simon Brown). Sections 1–3 below are the
  first three C4 levels — System Context, Containers, Components — stated in
  both a diagram and a table each. The fourth C4 level, Code, is intentionally
  not duplicated here; it already exists as the source files themselves plus
  `docs/GUIDE.md` section 5–11's line-level walkthroughs.
- **ADRs** (Architecture Decision Records — Michael Nygard's pattern for
  logging *why* a structural decision was made, not just what it is). This
  framework already keeps one: [`.cortex/state/DECISIONS.md`](.cortex/state/DECISIONS.md),
  append-only, one line per decision with its rationale. Section 7 below
  explains how the two documents relate: this file describes the current
  shape of the system; DECISIONS.md is the log of how it got that shape and
  is the durable record any future structural change must add to.

Every acronym is spelled out the first time it appears in each numbered
section below, so the sections can be read out of order; a full alphabetical
list is in the Glossary at the end.

---

## 1. System context (C4 level 1)

Who and what the framework talks to, and across which boundary.

```mermaid
flowchart LR
    Owner["Human owner\n(approves gates,\nreads TEAM BRIEF)"]
    Runtime["AI coding assistant runtime\n(Cursor / Claude Code / any\nAGENT.md-reading assistant)"]
    Coco["Cortex Code \"Coco\"\n(Snowflake's agent CLI)"]
    Repo["Geppetto framework instance\n(this repository)"]
    Snowflake["Snowflake account\n(SQL objects, RBAC roles,\nCortex EMBED_TEXT)"]
    MCP["MCP servers\n(e.g. GitHub, via .cortex/mcp/mcp.json)"]
    A2A["External agents\n(outside this repo/runtime)"]

    Owner -- "kickoff prompt, gate approvals\n(gate_review.py)" --> Repo
    Repo -- "TEAM BRIEF, execution DAG,\ngate requests" --> Owner
    Runtime -- "reads AGENT.md first,\nruns the agent loop" --> Repo
    Coco -- "reads .cortex/ natively\n(hooks, commands, skills)" --> Repo
    Repo -- "governed SQL\n(run_sql_readonly / run_sql_write)" --> Snowflake
    Repo -- "tool calls\n(allow-listed per agent)" --> MCP
    Repo -- "A2A envelope,\nmapped 1:1" --> A2A
```

| Actor / external system | Relationship to the framework |
|---|---|
| **Human owner** | Sole approver of G2 (single approval) and G3 (dual approval) gates (`docs/HITL.md`); reads and approves the TEAM BRIEF / execution DAG (directed acyclic graph) before any multi-agent work executes. |
| **AI coding assistant runtime** (Cursor, Claude Code, or any other) | Supplies the model loop. The framework is deliberately runtime-agnostic: `AGENT.md` at the repo root is the one canonical entry point every runtime is wired to read first (`docs/RUNTIMES.md`). |
| **Cortex Code ("Coco")** | Snowflake's own agent CLI; reads the `.cortex/` tree in this framework's own conventions natively (no adapter needed), and is the "ground truth" teammate dispatched to for Snowflake-side work via `$coco-teammate` / `coco_dispatch.py`. |
| **Snowflake account** | Backing store for the governed SQL tools and the optional Cortex-hosted embedding model (`SNOWFLAKE.CORTEX.EMBED_TEXT`); reached only through the two allow-listed tools, never ad hoc. |
| **MCP (Model Context Protocol) servers** | Anthropic's open standard for connecting a model session to external tools over a common protocol. Registered once in `.cortex/mcp/mcp.json`; adding a server is itself a G2-gated change (`docs/SECURITY.md` §4). |
| **External agents** (outside this repo or runtime) | Reached only through the Agent2Agent (A2A) envelope schema, which is designed to map 1:1 onto the open A2A standard (`docs/A2A-PROTOCOL.md`) — see §5. |

---

## 2. Container view (C4 level 2)

"Container" here is the C4 sense — a separately runnable or independently
deployable unit — not a Docker container; nothing in this framework runs in
one today.

```mermaid
flowchart TB
    subgraph Governance["Governance layer — .cortex/"]
        Agents["agents/\nrole + pattern templates"]
        Skills["skills/\npattern-select, team-brief,\nhandoff, coco-teammate, ..."]
        Hooks["hooks/\ngates.policy.json + 4 lifecycle scripts"]
        Tools["tools/\nSQL tools, coco_dispatch,\ngate_review, feedback, report"]
        State[("state/\nPLAN · DECISIONS · EXECUTION_PLAN\nmailboxes · memory · traces")]
    end

    subgraph Core["Algorithmic core — context_manager/"]
        Budget["budget.py — tier allocation"]
        Scoring["scoring.py — fused relevance"]
        Selector["selector.py — MMR selection"]
        Compactor["compactor.py — hysteresis"]
        Memory["memory.py — retention + eviction"]
        Envelopes["envelopes.py — A2A helpers"]
        Embeddings["embeddings.py — Cortex or lexical"]
        Patterns["patterns.py — topology decision tree"]
    end

    Harness["harness/runner.py\nheadless loop: AGENT.md -> budgets\n-> memory -> agent CLI -> trace"]
    Contracts["contracts/\nper-role summary schemas\n+ envelope.schema.json"]
    Packaging["packaging/\nbuild_plugin.py, build_native_app.py"]
    Evals["evals/\ntasks.jsonl + run_evals.py"]

    Harness --> Budget
    Harness --> Memory
    Harness --> Agents
    Harness --> Contracts
    Harness --> State
    Agents --> Skills
    Skills --> State
    Tools --> Hooks
    Hooks --> State
    Selector --> Scoring
    Memory --> Selector
    Memory --> Embeddings
    Compactor --> State
    Packaging -.->|"build-only,\nnever deploys"| DistOut[("dist/\ngitignored")]
    Evals -.->|"scores"| Patterns
```

| Container | Responsibility | Runs as |
|---|---|---|
| **Governance layer** (`.cortex/`) | Roles, skills, HITL (human-in-the-loop) gate policy and enforcement scripts, tools, and the durable state store. This is the part every agent runtime reads directly. | Files read by the runtime's own agent loop; hook scripts run as subprocesses at lifecycle events. |
| **Algorithmic core** (`context_manager/`) | Dependency-free Python implementing the context-window budgeting, retrieval scoring/selection, compaction, and long-term memory math from `docs/DESIGN.md` §4–6. | Importable library; stdlib-only except `embeddings.py`, which degrades to a lexical scorer without Snowflake credentials. |
| **Headless harness** (`harness/runner.py`) | The one piece that actually closes the loop end to end without a human driving a chat UI: parses an `AGENT.md`, allocates its tier budgets, injects scored memory notes, assembles the system prompt plus summary contract, subprocesses the configured agent CLI, checks the returned contract, and appends a trace record. | CLI / importable `run()` function; the executor is a swappable callable (`AGENT_CLI` env var; default `claude`). |
| **Contracts** (`contracts/`) | The schema each role's return summary must conform to, plus the JSON Schema for the A2A envelope. The only channel information survives through when a subagent's context window is discarded. | Static Markdown/JSON, read by the harness and by hand. |
| **Packaging** (`packaging/`) | Builds distributable artifacts: a Cortex Code plugin, a Snowflake Native App project. | Local build scripts only; output is gitignored `dist/`; deploying the output is a separate, explicitly gated action. |
| **Evals** (`evals/`) | Fixed task briefs (`tasks.jsonl`) replayed against pattern selection and the guardrail scripts; the regression gate for any AGENT.md, contract, or parameter change. | `run_evals.py`, invoked by `setup.sh`/`setup.ps1` and by hand. |

---

## 3. Component view (C4 level 3) — the two richest containers

### 3.1 Algorithmic core (`context_manager/`)

| Component | Role | Algorithm family |
|---|---|---|
| `budget.py` | Splits the usable context window across four tiers (system, memory, retrieval, history) under floors plus proportional fill. | Constrained linear allocation. |
| `scoring.py` | Fuses three relevance channels — embedding cosine similarity, BM25 (Best Match 25, a classic keyword-ranking function), and exact entity/identifier overlap — into one score per candidate item, then applies exponential recency decay. | Weighted multi-signal fusion + exponential decay. |
| `selector.py` | Greedily fills a tier's token budget from scored candidates with a Maximal Marginal Relevance (MMR) redundancy penalty, so near-duplicate chunks don't crowd out distinct ones. | Submodular maximization under a knapsack constraint. |
| `compactor.py` | Decides when to rewrite older history into a fixed anchored-summary skeleton, gated on two conditions that must both hold: a numeric utilization threshold and a semantic "safe boundary." | Hysteresis (two-threshold control, not a single trigger). |
| `memory.py` | Scores, promotes, injects, and evicts long-term memory notes based on recency, importance, and use frequency. | Three-factor retention scoring. |
| `envelopes.py` | Constructs, validates, and dedupes the Agent2Agent (A2A) JSON envelopes used for inter-agent messaging. | Message-envelope helpers. |
| `embeddings.py` | Wraps `SNOWFLAKE.CORTEX.EMBED_TEXT` when credentials are present; falls back to a dependency-free lexical scorer otherwise. | Pluggable embedding provider. |
| `patterns.py` | The eight-topology decision tree as code — the programmatic twin of `docs/PATTERNS.md` and the `$pattern-select` skill. | Deterministic decision tree over six scored task features. |

### 3.2 Governance layer (`.cortex/`)

| Component | Role |
|---|---|
| `agents/<role>/AGENT.md` | Per-role configuration (explorer, builder, orchestrator, reviewer): front-matter tool allow/deny lists, context budget weights, and the system-prompt body. `agents/_patterns/<name>.md` holds the eight topology wiring templates (single, pipeline, router, parallel, orchestrator-workers, evaluator-optimizer, hierarchical, blackboard). |
| `skills/` | In-chat invocable procedures (`$pattern-select`, `$team-brief`, `$handoff`, `$coco-teammate`, `$knowledge-representation`, `$compaction`, `$template-maintenance`). |
| `hooks/hooks.json` + `hooks/scripts/*.py` | Four lifecycle hooks — `PreToolUse` (the gate check), `PostToolUse` (append-only tool trace), `PreCompact` (compaction sanity check), `SessionStart` — mapped onto the equivalent lifecycle events in every supported runtime. `hooks/gates.policy.json` is the editable gate-class table. |
| `tools/` | The concrete tools: `sql_tools.py` (governed `run_sql_readonly`/`run_sql_write`, wired against `connections.toml`), `coco_dispatch.py` (drives Cortex Code over `cortex acp serve`), `gate_review.py` (the human-only approval terminal UI — refuses non-interactive stdin on purpose), `feedback.py`, `report.py`. `REGISTRY.md` is the standards checklist every tool must satisfy: stated privilege, idempotency key on writes, declared timeout, ~2k-token output cap with a full-result pointer, no ambiguous near-duplicate tools, and hook-level tracing. |
| `state/` | The single shared long-term memory, since agent-runtime sessions do not persist context on their own: `PLAN.md` and `DECISIONS.md` (orchestrator-owned), `EXECUTION_PLAN.md` (the approved DAG), `messages/<agent>/inbox/` (A2A mailboxes), `memory/` (promoted notes), `traces/` (append-only JSON Lines — JSONL — event logs), `gates/` (pending/approved/denied approval files), `locks/` (the rare shared-resource mutex). Every path under `state/` has exactly one designated writer (`docs/CONCURRENCY.md` §1) — this single-writer rule is what makes concurrent agents safe without a database. |

---

## 4. Runtime view — one task, end to end

```mermaid
sequenceDiagram
    participant Owner as Human owner
    participant Orch as Orchestrator (main session)
    participant Pat as patterns.py / $pattern-select
    participant Spec as Specialist agent (e.g. builder)
    participant Harn as harness/runner.py
    participant Gate as pre_tool_gate.py
    participant State as .cortex/state/

    Owner->>Orch: task brief (KICKOFF_PROMPT.md or ad hoc)
    Orch->>Pat: score 6 task features (D, I, S, A, Q, B)
    Pat-->>Orch: pattern choice + notes
    Orch->>State: write PLAN.md entry + EXECUTION_PLAN.md (DAG)
    Orch->>Owner: TEAM BRIEF — stop, wait for "approved"
    Owner-->>Orch: approved
    Orch->>Harn: run(AGENT.md, task) for each spawned specialist
    Harn->>Harn: allocate tier budgets (budget.py)
    Harn->>State: inject scored memory notes (memory.py + selector.py)
    Harn->>Spec: assembled system prompt + contract + memory
    Spec->>Gate: tool call (e.g. run_sql_write)
    alt gate class G2/G3
        Gate->>State: write <id>.pending.json, exit 2 (blocked)
        Owner->>State: rename to <id>.approved.json
        Spec->>Gate: identical re-attempt (args digest must match)
        Gate-->>Spec: allow
    else gate class G0/G1
        Gate-->>Spec: allow, trace only
    end
    Spec-->>Harn: final message
    Harn->>Harn: check_contract() against summary schema
    Harn->>State: append traces/runs.jsonl
    Spec-->>Orch: contract-conformant summary only (not raw context)
    Orch->>State: fan-in / next stage per pattern
```

The load-bearing property in this diagram: a specialist's raw context window
never reaches the orchestrator. Only the contract-shaped summary does — the
"context isolation as the primary memory mechanism" design point in
`docs/DESIGN.md` §2.1 — and every write with real-world side effects
(schema changes, RBAC (role-based access control) grants, anything past a
configurable cost threshold) passes through the same gate check regardless
of which agent or which runtime issued it.

---

## 5. Cross-cutting concerns and their standards

| Concern | Framework mechanism | Open standard / industry reference |
|---|---|---|
| **Cross-agent messaging** | JSON envelope (`id, ts, from, to, type, correlation_id, priority, contract, payload, token_budget`), delivered via file-based mailboxes in-run. | Field shape is designed to map 1:1 onto **A2A (Agent2Agent)**, the open agent-interoperability protocol originated at Google and contributed to the Linux Foundation. In-run delivery is this framework's own zero-infrastructure implementation; the standard is the target wire format for talking to agents outside this repo (`docs/A2A-PROTOCOL.md`). |
| **Tool access** | Per-agent allow/deny lists in `AGENT.md` front matter; external tool servers registered once in `.cortex/mcp/mcp.json`. | **MCP (Model Context Protocol)**, Anthropic's open standard for connecting a model session to external tools and data sources over one common interface, now supported by multiple model providers and IDEs. |
| **Topology selection** | Eight seeded patterns (single, pipeline, router, parallel, orchestrator-workers, evaluator-optimizer, hierarchical, blackboard), chosen by a scored decision tree (`docs/PATTERNS.md`, `context_manager/patterns.py`). | Directly descended from the workflow-vs-agent taxonomy in Anthropic's "Building Effective Agents" guidance (prompt chaining, routing, parallelization, orchestrator-workers, evaluator-optimizer) plus two extensions (hierarchical, blackboard) documented as this framework's own additions. |
| **Human oversight** | Four gate levels G0 (auto, logged) through G3 (dual human approval), enforced by a pre-tool hook and an approval-file protocol; nothing at G2/G3 executes without a human renaming a file. | Aligned with the **NIST AI RMF** (National Institute of Standards and Technology's Artificial Intelligence Risk Management Framework) "Govern" and "Manage" functions, which call for human oversight commensurate with an action's risk tier; the gate-class table in `.cortex/hooks/gates.policy.json` is this framework's concrete instantiation of that tiering. |
| **Security** | Least-privilege tool lists, prompt-injection handling (tool/web content is always treated as data, never instructions), secrets kept out of every tracked file, egress allow-listing, full audit trail, sandboxed execution (`docs/SECURITY.md`). | Maps onto the **OWASP (Open Worldwide Application Security Project) Top 10 for LLM Applications**, specifically LLM01 (prompt injection), LLM02 (insecure output handling), LLM06 (sensitive information disclosure), and LLM08 (excessive agency) — the last of which is exactly what the gate system exists to bound. |
| **Access control on data tools** | Snowflake **RBAC (role-based access control)** is the floor for the SQL tools; read-only agents run under read-only roles regardless of what the tool layer permits. | Standard least-privilege / role-based access-control practice (NIST SP 800-53's AC family is the reference model most enterprises already audit against). |
| **Concurrency safety** | Single-writer rule per state path; atomic lock files with a time-to-live (TTL); a parallelization payoff test before any fan-out (`docs/CONCURRENCY.md`). | The payoff test is a restatement of **Amdahl's law** (speed-up from parallelizing a fraction *f* of a task is bounded by `1/((1-f) + f/K)`) applied to agent fan-out, including its token-cost analogue. |
| **Retrieval relevance** | Fused scoring across embedding similarity, keyword match, and identifier overlap. | **BM25 (Okapi Best Match 25)**, the standard term-weighting function behind most production search engines (Elasticsearch, Lucene), is one of the three fused channels; recency decay follows the exponential half-life form used across spaced-repetition and forgetting-curve literature. |
| **Context selection under budget** | Greedy selection with a redundancy penalty against already-selected items. | **Maximal Marginal Relevance (MMR)** (Carbonell & Goldstein, 1998) for the redundancy penalty; the greedy algorithm's constant-factor optimality bound for monotone submodular objectives under a cardinality/knapsack constraint (Nemhauser, Wolsey & Fisher, 1978) is why greedy selection — not exhaustive search — is the correct engineering choice here, not merely a shortcut. |
| **Long-term memory** | Three-factor retention score (recency, importance, use frequency), promotion at compaction time, similarity-based deduplication. | The same three-factor scoring shape as the "generative agents" memory-stream architecture (Park et al., 2023), now the de facto pattern across production agent-memory systems. |
| **Structured logging** | Every tool call, gate event, and run appended as one JSON object per line under `.cortex/state/traces/`. | **JSONL (JSON Lines)**, the same append-only, one-record-per-line discipline used by structured observability pipelines generally (e.g. OpenTelemetry span exporters) — this framework does not emit the OpenTelemetry wire format, but follows the same operational discipline: never mutate a past record, always append. |
| **Write reliability** | Idempotency keys required on every write tool; retries capped with exponential backoff and jitter before escalating via an `error` envelope. | Standard distributed-systems reliability pattern documented in most public API design guides (e.g. Stripe's and AWS's idempotency-key conventions) for making retried writes safe. |
| **Architecture decisions** | One append-only file, one line per decision, with rationale. | **ADR (Architecture Decision Record)**, Michael Nygard's pattern for keeping the *why* behind a structural choice next to the code instead of losing it to chat history. |

---

## 6. Implementation status — what fills the gaps, and what's still open

This is the honest current state, cross-checked against the source files
(not just the plan documents) as of this writing.

| Area | Status | Evidence / gap |
|---|---|---|
| Scaffold, gates, evals, unit tests | **Done** | 8/8 `evals/tasks.jsonl` cases and 66/66 unit tests pass via `./setup.sh`. |
| Pattern selection (topology decision tree) | **Done**, code + skill + docs agree | `context_manager/patterns.py` mirrors `docs/PATTERNS.md` exactly; covered by evals t1–t3. |
| Governed SQL tools | **Done**, ahead of `docs/BUILD_PLAN.md` | `docs/BUILD_PLAN.md` Phase 0.2 still lists "wire real tools" as open, but `.cortex/tools/REGISTRY.md` records `run_sql_readonly`/`run_sql_write` as wired since 2026-07-11 against `connections.toml`, with the G2 approval-file protocol self-enforced inside `run_sql_write`. **`docs/BUILD_PLAN.md` is stale on this line and should be updated to Done.** |
| Headless harness (`harness/runner.py`) | **Partial** | Budget allocation, memory injection, contract checking, and trace-writing are implemented and unit-tested. The executor is a single concrete implementation (subprocessing the `claude` CLI via `AGENT_CLI`); no second executor (e.g. an Agent SDK–based one, per `docs/BUILD_PLAN.md` 1.1) exists yet to prove the "swappable executor" design actually swaps. |
| Compaction | **Partial** | `compactor.py` implements the hysteresis trigger; `docs/BUILD_PLAN.md` 1.3 calls for connecting it to *real* token counts and logging before/after to traces from a live run — not yet exercised end to end outside the harness dry-run path. |
| Embeddings | **Partial by design** | `embeddings.py` wraps Cortex `EMBED_TEXT` when credentials exist and degrades to the lexical scorer otherwise; the Cortex path is unexercised without live Snowflake credentials. |
| A2A cross-runtime messaging | **Partial** | In-run file mailboxes and the envelope schema are implemented and tested (`tests/test_envelopes.py`). The mapping onto the actual external A2A wire protocol — talking to an agent outside this repo/runtime — is documented as a design target in `docs/A2A-PROTOCOL.md` but has no implementation or test yet. |
| Multi-agent parallel execution | **Planned** | `docs/BUILD_PLAN.md` Phase 2.2: "first real parallel run behind the independence + payoff tests" has not happened; only the guardrail scripts (g1–g3 evals) are exercised so far. |
| Evaluator-optimizer loop on real work | **Planned** | `docs/BUILD_PLAN.md` Phase 2.3, not started. |
| Observability report loop | **Partial** | `traces/*.jsonl` are written by the hooks and harness; `.cortex/tools/report.py` reads them back. Not yet run against a live multi-agent session with real gate events. |
| The T1–T8 experiment program (`docs/ALGORITHMS.md` Part III) | **Planned**, none started | Explicitly ordered by risk-adjusted value in `docs/BUILD_PLAN.md` Phase 3; each is gated on "one variable per experiment" with binding kill criteria. |
| Git history | **Fixed by this session** | The repository had zero commits despite a complete working tree; see the commit accompanying this document. |

---

## 7. Architecture decisions

Structural choices and their rationale are **not** duplicated into this
file — they live in [`.cortex/state/DECISIONS.md`](.cortex/state/DECISIONS.md)
as an append-only Architecture Decision Record (ADR) log, one line per
decision: date, decision, rationale. Any change that alters a container or
component boundary described in §§2–3 above — not a routine bug fix — should
add a line there, and this document should be updated in the same change if
the diagram or table it affects is now wrong. `docs/BUILD_PLAN.md` §6 above
is itself an example of exactly the drift this rule exists to prevent.

---

## 8. Where to go for more detail

| Question | Document |
|---|---|
| Why each design choice was made, with the underlying math | [`docs/DESIGN.md`](docs/DESIGN.md) |
| Full mathematical lineage, industry provenance, and the experiment ledger with verification status | [`docs/ALGORITHMS.md`](docs/ALGORITHMS.md) |
| Every file explained, line-referenced | [`docs/GUIDE.md`](docs/GUIDE.md) |
| The eight topologies and the scored decision tree | [`docs/PATTERNS.md`](docs/PATTERNS.md) |
| Gate levels and the approval-file protocol | [`docs/HITL.md`](docs/HITL.md) |
| Envelope schema, mailboxes, delivery rules | [`docs/A2A-PROTOCOL.md`](docs/A2A-PROTOCOL.md) |
| Single-writer rule, locks, the parallelization payoff test | [`docs/CONCURRENCY.md`](docs/CONCURRENCY.md) |
| Security controls | [`docs/SECURITY.md`](docs/SECURITY.md) |
| Traces, budget ledger, eval regression rule | [`docs/OBSERVABILITY.md`](docs/OBSERVABILITY.md) |
| Per-runtime wiring instructions | [`docs/RUNTIMES.md`](docs/RUNTIMES.md) |
| What to build next, in order | [`docs/BUILD_PLAN.md`](docs/BUILD_PLAN.md) (see §6 above for one correction) |
| Interactive, drillable version of all of the above | [`docs/index.html`](docs/index.html) |

---

## Glossary

- **A2A (Agent2Agent)** — open protocol for agent-to-agent interoperability across runtimes, originated at Google, contributed to the Linux Foundation.
- **ADR (Architecture Decision Record)** — a short, durable record of a structural decision and its rationale (Michael Nygard's pattern).
- **BM25 (Best Match 25 / Okapi BM25)** — a classic term-weighting ranking function used by most production search engines.
- **C4 model** — Context, Containers, Components, Code: a four-level notation for describing software architecture (Simon Brown).
- **DAG (directed acyclic graph)** — a graph with directed edges and no cycles; used here for the execution plan naming agents, branches, and dependencies.
- **HITL (human-in-the-loop)** — a control point requiring human action (notification or approval) before an agent proceeds.
- **JSONL (JSON Lines)** — a text format with one JSON object per line, used for all append-only trace logs here.
- **MCP (Model Context Protocol)** — Anthropic's open standard for connecting a model session to external tools and data sources.
- **MMR (Maximal Marginal Relevance)** — a selection method that trades off relevance against redundancy against already-chosen items (Carbonell & Goldstein, 1998).
- **NIST AI RMF** — the U.S. National Institute of Standards and Technology's Artificial Intelligence Risk Management Framework.
- **OWASP (Open Worldwide Application Security Project) Top 10 for LLM Applications** — the community-maintained ranked list of the most critical security risks specific to large-language-model applications.
- **RBAC (role-based access control)** — restricting system access based on a subject's assigned role rather than its identity alone.
- **TTL (time to live)** — the duration after which a held resource (here, a lock file) is considered stale and reclaimable.
