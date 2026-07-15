# "Geppetto" (THE_COCO_CREATOR) — Build Plan
Owner: Ishmael (HITL on every phase gate). Status: scaffold complete, tested
in-sandbox; this plan turns the scaffold into the production framework.

## Phase 0 — Bring-up (first session, ~1 day)
0.1 Scaffold into the repo; run `./setup.sh` (Windows: `setup.ps1`) — one shot: creates .venv, installs requirements.txt, runs the evals (expect 3/3).
0.2 DONE (2026-07-11). Wire real tools: run_sql_readonly / run_sql_write are
    implemented against connections.toml and registered in
    .cortex/tools/REGISTRY.md with gate class; run_sql_write self-enforces
    the G2 approval-file protocol. See ARCHITECTURE.md §6 for the full
    implementation-status map.
0.3 Fire a G2 gate on purpose; practice the approve/deny flow end to end.
0.4 Tune gates.policy.json to your actual risk appetite. HITL gate: sign off in DECISIONS.md.

## Phase 1 — Context manager in the loop (week 1)
1.1 Agent SDK harness: headless runner that loads an AGENT.md, allocates tier
    budgets (budget.py), injects memory (memory.py), runs the loop.
1.2 Embeddings: wrap SNOWFLAKE.CORTEX EMBED_TEXT as the `embed` callable;
    keep the lexical fallback for offline runs.
1.3 Compaction: connect CompactionGovernor to real token counts; compaction
    skill renders the anchored skeleton; log before/after to traces.
1.4 Expand evals/tasks.jsonl to 20+ briefs from real Painter work.
    Exit criterion: full task end-to-end with ledger in PLAN.md.

## Phase 2 — Multi-agent operations (weeks 2-3)
2.1 Envelope helpers (send/ack/dedupe) as a small module; mailbox polling.
2.2 First real parallel run behind the independence + payoff tests (K<=4).
2.3 Evaluator-optimizer loop live on a real migration script.
2.4 Observability: run.jsonl populated every turn; simple ledger report script.

## Phase 3 — The experiment program (ongoing; one card at a time)
Order by risk-adjusted value from ALGORITHMS.md Part III:
T4 tail-aware budgets (free, traces exist) -> T7 decision hysteresis (one
field, one rule) -> T2 saturating aggregation -> T3 belief half-lives ->
T6 spectral loop detection -> T1 token shadow prices -> T5 surprisal gating
(with fluency-bias control) -> T8 hyperbolic retrieval (flagged riskiest).
Rule: one variable per experiment; kill criteria are binding; results to
DECISIONS.md.

## Standing rules for the build itself
- The framework builds itself: use $pattern-select / /pattern-select on every
  phase task; dogfood gates, envelopes, and compaction from day one.
- No AGENT.md, contract, or parameter change merges without an eval run.
- [U]-status claims in ALGORITHMS.md get verified before any external doc ships.
