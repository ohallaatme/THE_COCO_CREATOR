# Agent Framework Design for Cortex Code
## AGENT.md-driven agents with quantitative context management

**Version:** 0.1 draft · **Date:** 2026-07-09

---

## 1. What this document covers

A design for an agentic framework that runs on top of Snowflake Cortex Code (CLI, Desktop, or the Agent SDK in headless mode). It has three parts: the agent model and the AGENT.md file specification (Section 2–3), the context management system with the mathematics that drive it (Section 4–6), and industry guidance on why each choice matches current production practice (Section 7).

Terminology used throughout, defined once: a **token** is the unit of text the model reads; the **context window** is the maximum tokens the model can see per call; **compaction** means rewriting older conversation history into a shorter summary; **retrieval** means pulling stored text back into the window on demand; **BM25** (Best Match 25) is a classic keyword-relevance ranking function; an **embedding** is a numeric vector representing the meaning of a text chunk; **MCP** (Model Context Protocol) is the open standard Cortex Code uses to connect external tools.

---

## 2. Agent model

### 2.1 Topology: one orchestrator, N specialists

The framework uses a hub-and-spoke topology that matches Cortex Code's native subagent model, where each spawned agent runs in its own conversation with its own context window and returns only a final summary to the parent.

```
                 ┌────────────────────┐
                 │  Orchestrator      │  owns: task plan, budget ledger,
                 │  (main session)    │  routing table, shared scratchpad
                 └───┬────┬────┬──────┘
                     │    │    │
        ┌────────────┘    │    └────────────┐
        ▼                 ▼                 ▼
  ┌──────────┐      ┌──────────┐      ┌──────────┐
  │ Explorer │      │ Builder  │      │ Reviewer │   each: own AGENT.md,
  │ agent    │      │ agent    │      │ agent    │   own context window,
  └────┬─────┘      └────┬─────┘      └────┬─────┘   returns summary only
       │                 │                 │
       └────────► shared file scratchpad ◄─┘
                  (.cortex/state/*.md)
```

Design consequences:

1. **Context isolation is the primary memory mechanism.** A subagent can burn 100k tokens exploring a schema; the orchestrator receives a 500-token summary. Information flows back only through that summary, so summaries are a contract, not an afterthought (see Section 3.3).
2. **The file system is the shared long-term memory.** Cortex Code sessions do not persist context across sessions, so anything that must survive lives in files: `AGENTS.md` for standing project rules (auto-loaded by Cortex Code from the workspace root), per-agent `AGENT.md` files, and a `.cortex/state/` scratchpad directory for structured notes.
3. **Routing is description-driven.** Cortex Code selects custom agents based on their descriptions, so each AGENT.md description is written as a routing hint ("Use when…"), not marketing copy.

### 2.2 Recommended repository layout

```
project/
├── AGENTS.md                      # project-wide rules, auto-loaded by Cortex Code
├── .cortex/
│   ├── skills/                   # custom skills ($skill-name invocations)
│   ├── agents/
│   │   ├── explorer/AGENT.md
│   │   ├── builder/AGENT.md
│   │   └── reviewer/AGENT.md
│   └── state/
│       ├── PLAN.md                # living task plan (orchestrator-owned)
│       ├── DECISIONS.md           # append-only decision log
│       └── memory/                # scored long-term memory entries (Section 6)
└── src/ ...
```

`AGENTS.md` holds only what applies to *every* conversation: build commands, conventions, hard constraints. Everything agent-specific lives in that agent's AGENT.md. This keeps the always-loaded baseline small — the single most cost-effective context optimization available.

---

## 3. AGENT.md specification

### 3.1 File format

YAML front matter (machine-read configuration) followed by Markdown body (the agent's system-prompt content). Front matter is deliberately small; the body is where behavior lives.

```yaml
---
name: explorer
version: 1.2.0
description: >
  Use when the task requires reading or mapping unfamiliar code, schemas,
  or Snowflake objects before any change is made. Read-only. Returns a
  structured map, never edits files.
model: default            # or a cheaper model for read-only work
tools:
  allow: [read_file, grep, list_dir, run_sql_readonly]
  deny:  [write_file, run_shell]
context:
  window_target: 0.60      # keep utilization at/below 60% of window (Section 5.4)
  budget:                  # tier shares, must sum ≤ 1.0 (Section 5.1)
    system: 0.08
    memory: 0.07
    retrieval: 0.35
    history: 0.50
  compaction:
    u_high: 0.75           # hysteresis upper bound
    u_low: 0.40            # post-compaction target
    boundary: semantic     # compact only at subtask boundaries
memory:
  half_life_hours: 72      # recency decay for this agent's memories
  promote_threshold: 0.55  # score above which a note enters long-term memory
summary_contract: schema/explorer-summary.md
---

# Explorer

## Mission
Map the requested area of the codebase or Snowflake account and return
a summary conforming to the summary contract. Never modify anything.

## Method
1. Start from the entry points named in the task brief.
2. Prefer breadth-first: list before reading, read headers before bodies.
3. Write intermediate findings to .cortex/state/ as you go, not at the end.

## Constraints
- Fully qualify all Snowflake object names.
- If a table is masked or inaccessible, record the fact; do not retry.

## Output
Return ONLY the summary contract format. No prose outside it.
```

### 3.2 Field semantics

**`description`** is the routing surface. The orchestrator (and Cortex Code's own agent selection) matches tasks against it, so it must state the trigger condition, the capability boundary (read-only vs. read-write), and the return type.

**`tools.allow`/`deny`** implements least privilege. A small, non-overlapping tool set also improves behavior directly: ambiguous or near-duplicate tools force the model to waste turns choosing between them.

**`context`** parameterizes the algorithms in Sections 5–6 per agent. An explorer wants a large retrieval share; a builder wants a large history share (it needs its own recent edits); a reviewer wants a large retrieval share pointed at diffs.

**`summary_contract`** points to a template the agent must fill when returning to the orchestrator. Because summaries are the *only* channel back, an unstructured summary loses information nondeterministically. A contract makes the loss predictable: what fields exist is fixed; only their contents vary.

### 3.3 Summary contracts

Every specialist ships with a contract file, for example:

```markdown
# Explorer Summary
## Scope covered        (what was and was not examined)
## Map                  (entities found: path/object → one-line purpose)
## Risks and unknowns   (open questions, access failures)
## Recommended next step
## Pointers             (file paths / object names for follow-up retrieval)
```

The `Pointers` section matters most: it lets the orchestrator retrieve detail *later, on demand* instead of carrying it now — the "just-in-time" pattern in Section 7.

---

## 4. Context management: the model

Treat the context window as a portfolio under a hard budget. Every candidate item i (a message, a tool result, a retrieved chunk, a memory note) has a token cost c_i and an estimated value v_i for the current step. The system answers three questions each turn:

1. **Allocation** — how many tokens does each tier get? (Section 5.1)
2. **Selection** — which items fill each tier's budget? (Section 5.2–5.3)
3. **Lifecycle** — when do items get compacted, evicted, or promoted to long-term memory? (Sections 5.4, 6)

Four tiers, matching current production practice:

| Tier | Contents | Refresh | Typical share |
|---|---|---|---|
| T1 System | AGENT.md body + AGENTS.md | per session | 5–10% |
| T2 Memory | promoted long-term notes | per task | 5–10% |
| T3 Retrieval | chunks pulled for this step | per turn | 20–40% |
| T4 History | conversation + tool results | per turn | 40–60% |

---

## 5. The algorithms

> Deep dive available: docs/ALGORITHMS.md covers each algorithm's branch of mathematics, historical origin, other uses, pros/cons, and when to prefer an alternative.


### 5.1 Tier budget allocation (floors plus proportional fill)

Let W be the window size and τ ∈ (0,1] the utilization target (`window_target`). The usable budget is B = τ·W. Each tier k has a floor f_k (minimum tokens to function) and a weight w_k from AGENT.md. Allocate:

```
B_k = f_k + w_k / (Σ_j w_j) · (B − Σ_j f_j)
```

Floors guarantee no tier starves (e.g., T1 always fits fully — never truncate the agent's own instructions). Unused budget in one tier rolls into T3 retrieval, the tier with the highest marginal value per token in practice.

Why τ < 1: model performance degrades as input length grows even when retrieval of the needed fact is perfect — the "context rot" effect. Filling the window to 100% buys tokens that are worth less than the ones they crowd. τ = 0.6 is a sound default for work-heavy agents; raise it only with evaluation evidence.

### 5.2 Item scoring (fused relevance)

For each candidate item d against the current step's query q, compute a fused score from three normalized channels — embedding similarity, BM25 keyword match, and entity/identifier overlap (exact matches on table names, file paths, function names, which pure embeddings under-weight):

```
s(d, q) = α·ŝ_emb(d,q) + β·ŝ_bm25(d,q) + γ·ŝ_ent(d,q)
```

with α + β + γ = 1 and each channel min-max normalized over the candidate set. Then apply recency decay multiplicatively:

```
score(d) = s(d,q) · e^(−λ·Δt_d),   λ = ln 2 / h
```

where Δt_d is the item's age and h is the half-life from AGENT.md (`half_life_hours`). Multi-signal fusion of exactly this shape (semantic + BM25 + entity) is what current memory-system benchmarks credit for the largest gains on temporal and multi-hop queries. Starting weights: α = 0.5, β = 0.3, γ = 0.2; tune per agent with evals, not intuition.

For code and schema work, set γ higher (0.3–0.4): identifier match is a stronger signal than prose similarity when the query names a specific object.

### 5.3 Selection under budget (greedy knapsack with redundancy penalty)

Filling tier T3's budget B₃ with the highest-scoring items is wrong when items overlap: two chunks of the same file both score high and say the same thing. Model the value of a *set* S as submodular (diminishing returns) and select greedily with a Maximal Marginal Relevance (MMR) penalty and cost normalization:

```
d* = argmax over d ∉ S of:
       [ θ·score(d) − (1−θ)·max_{d'∈S} sim(d, d') ] / c_d^ρ

subject to  Σ_{d∈S} c_d + c_{d*} ≤ B₃
```

- θ ∈ [0,1] trades relevance against diversity. θ = 0.7 is a good default; drop toward 0.5 for exploration tasks.
- Dividing by cost c_d^ρ with ρ = 1 selects by value density (value per token). Use ρ = 0.5 when a few long, high-value items should still beat many short mediocre ones.
- Greedy selection for a monotone submodular objective under a knapsack constraint carries a constant-factor optimality guarantee (the classic (1 − 1/e) ≈ 0.63 bound for the cardinality case), which is why greedy — not exact optimization — is the industry-standard choice: near-optimal at O(n·|S|) similarity comparisons.

Stop early if the best remaining marginal gain falls below a floor ε (e.g., 5% of the first item's gain). An unfilled budget is fine; padding with weak context is not.

### 5.4 Compaction (hysteresis trigger, semantic boundary, anchored rewrite)

Compaction is governed by two conditions that must *both* hold:

**Numeric condition (hysteresis).** Let u = tokens_used / W. Arm compaction when u ≥ u_high (default 0.75); after compacting, reduce to u_low (default 0.40). The gap between the two thresholds prevents thrash — compacting every turn as usage hovers around a single threshold.

**Semantic condition (boundary detection).** Fire only at a safe boundary: a subtask just resolved, a tool loop just converged, or the plan just advanced a step. Recent work shows agents that decide *when* to compact (safe boundary) rather than compacting on a raw counter match or beat threshold compaction at 30–70% lower cost, because firing mid-derivation destroys partial results at the most expensive possible moment. Implementation: the orchestrator exposes a `compact_now` tool with a rubric in AGENT.md ("call after a subtask resolves; never call mid-edit or mid-debug"), and the numeric condition merely arms it.

**What the compactor writes (anchored summary).** Compaction is a rewrite into a fixed skeleton, not free-form summarization:

```markdown
## Objective (verbatim from task brief — never re-summarize the goal)
## State (files/objects touched, current values of key variables)
## Decisions made (+ one-line rationale each)
## Failed approaches (so they are not retried)
## Open questions
## Next step
```

Anchoring the objective verbatim prevents goal drift across repeated compactions — the compounding-error failure mode of iterative summarization. Tool results older than the last boundary are the first content dropped: replace each with a one-line stub plus a pointer (`see .cortex/state/tool-log/0042.json`) so they remain retrievable.

Expected payoff: production reports show compaction cutting input tokens on long-running workflows by ~86% with no measurable quality change — it is the highest-leverage mechanism in this document.

### 5.5 Delegation decision (when to spawn a subagent)

Spawn a specialist instead of doing the work in the main window when the expected exploration cost exceeds the round-trip cost of isolation:

```
E[T_explore] > κ · (T_spawn + T_summary)
```

where T_spawn is the fixed overhead of the subagent's T1+T2 load, T_summary is the contract summary size, and κ ≥ 2 is a safety factor. Concretely: reading four large files to answer one question (~40k tokens) versus a 2k-token spawn plus 500-token summary clears the bar easily; a single grep does not. The orchestrator estimates E[T_explore] from the task brief (number of files/objects named × average size) — a rough estimate is sufficient because the decision has a wide margin in practice.

---

## 6. Long-term memory (promotion, retention, eviction)

Long-term memory is a directory of small Markdown notes (`.cortex/state/memory/`), each with front matter the framework maintains:

```yaml
---
created: 2026-07-09T14:00:00Z
last_used: 2026-07-09T15:30:00Z
uses: 3
importance: 0.8        # set at write time, 0–1
tags: [snowflake, rbac, painter-ir]
---
The PAINTER_APP role cannot see FINANCE_DB.*; all IR validation queries
must run under PAINTER_ADMIN.
```

### 6.1 Retention score

Each note carries a living score combining recency, importance, and usage frequency — the three-factor form popularized by the generative-agents line of work and used in essentially every production memory system since:

```
m_i = w_rec · e^(−λ·Δt_i) + w_imp · I_i + w_use · log(1 + n_i) / log(1 + n_max)
```

with defaults w_rec = 0.3, w_imp = 0.5, w_use = 0.2. Importance I_i is assigned by the writing agent on a 0–1 rubric embedded in AGENT.md (1.0 = hard constraint like an access rule; 0.5 = useful convention; 0.2 = incidental observation).

### 6.2 Lifecycle rules

- **Promotion.** During compaction, any "Decision" or "Failed approach" line whose projected m_i ≥ `promote_threshold` becomes a memory note. Failed approaches are deliberately promotable: preventing a retried dead end is worth more than most facts.
- **Injection.** At task start, T2's budget is filled by running the Section 5.3 selector over the memory directory with the task brief as the query.
- **Eviction.** Notes are never deleted, only demoted: below m_i = 0.15 a note moves to `memory/archive/`, excluded from the default selector but still greppable. Storage is cheap; context is not — eviction protects the *selector's candidate set quality*, not disk.
- **Deduplication.** Before writing a note, check max cosine similarity against existing notes; above 0.92, update the existing note (bump `uses`, refresh `last_used`) instead of writing a duplicate. This keeps the frequency signal honest.

---

## 7. Industry guidance and rationale

**Context engineering has displaced prompt engineering as the discipline.** The 2026 consensus is that agent failures are state-management failures, not prompt failures, and that production systems manage each context layer with an explicit module — which is exactly what Sections 5–6 give you per layer. The diagnostic question when an agent misbehaves is "which tier is leaking or starving?", and the tier budgets in AGENT.md make that question answerable from a log line.

**Just-in-time retrieval over pre-loading.** The strongest current guidance (Anthropic's context-engineering work and its descendants) is to keep lightweight identifiers — paths, object names, pointers — in context and fetch content at the moment of need. The summary-contract `Pointers` section, the tool-result stubs in Section 5.4, and the file-based scratchpad all implement this. Corollary: resist the urge to make AGENT.md files long. Everything that can be a pointer or a skill should be.

**Structured note-taking outside the window.** Having the agent write its own scratchpad to files and re-read it on demand is a documented production pattern; it is why `.cortex/state/` exists and why the explorer's method says "write findings as you go." Notes written at the end of a session are written by a model already suffering from a full window.

**Subagent isolation is the scaling mechanism, not a nice-to-have.** Cortex Code's own architecture — separate windows, summary-only return, parallel execution — is the platform-native expression of the "isolate" strategy the broader field converged on. Design agents around the summary bottleneck rather than fighting it.

**Compaction quality is a benchmark-verified win.** Multiple 2026 results agree: large token reductions (≈86% in one production security workflow) with flat quality, and semantic-boundary triggering beating numeric triggering on both score and cost. The two-condition trigger in Section 5.4 is the synthesis of those results.

**Context drift kills before context limits do.** Enterprise post-mortems attribute the majority of agent failures to drift and memory loss during multi-step reasoning, not raw window exhaustion — the justification for anchored objectives, decision logs, and verbatim goal preservation in the compaction skeleton.

**Platform specifics to respect.** Cortex Code auto-loads `AGENTS.md` from the workspace root; custom skills live in `.cortex/skills/` as Markdown; custom agents are configured with name, description, allowed tools, model, and system prompt; sessions do not persist context, so files are the only durable state; MCP servers registered once are available to every session; and the Agent SDK (Python/TypeScript) runs the same loop headlessly for embedding this framework in your own product. RBAC applies to everything the agent does, so encode role assumptions (like the PAINTER_ADMIN example) as high-importance memory notes rather than rediscovering them per session.

---

## 8. Parameter defaults, in one table

| Parameter | Symbol | Default | Where set |
|---|---|---|---|
| Utilization target | τ | 0.60 | AGENT.md `window_target` |
| Compaction arm/target | u_high / u_low | 0.75 / 0.40 | AGENT.md `compaction` |
| Fusion weights | α, β, γ | 0.5, 0.3, 0.2 (γ↑ for code) | per agent, eval-tuned |
| Recency half-life | h | 72 h | AGENT.md `half_life_hours` |
| MMR diversity | θ | 0.70 | selector config |
| Cost exponent | ρ | 1.0 | selector config |
| Selection stop floor | ε | 5% of first gain | selector config |
| Retention weights | w_rec, w_imp, w_use | 0.3, 0.5, 0.2 | memory config |
| Promotion threshold | — | 0.55 | AGENT.md `promote_threshold` |
| Eviction (archive) floor | — | 0.15 | memory config |
| Dedup similarity | — | 0.92 | memory config |
| Delegation safety factor | κ | 2 | orchestrator config |

Every default above is a starting point for evaluation, not a constant. The framework's last required component is therefore an eval harness: a fixed set of task briefs replayed against parameter variants, scored on task success, total tokens, and turns. Tune with that, one parameter at a time.

---

## 9. Build order

1. Repository layout + `AGENTS.md` + three AGENT.md files (explorer, builder, reviewer) with summary contracts. This alone captures most of the value.
2. File scratchpad conventions (`PLAN.md`, `DECISIONS.md`) and the anchored compaction skeleton as a skill.
3. The fused scorer and greedy selector over `.cortex/state/memory/` (a few hundred lines of Python via the Agent SDK).
4. Memory lifecycle (promotion at compaction time, retention scoring, archive eviction).
5. Eval harness; then tune Section 8's table.
