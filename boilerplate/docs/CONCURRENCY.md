# Concurrency Evaluation and Standards

## 1. Ownership: single-writer rule
Every file under `.cortex/state/` has exactly one writer:
- `PLAN.md`, `DECISIONS.md` — orchestrator only
- `messages/<agent>/inbox/` — anyone writes, only <agent> deletes/acks
- `memory/` — the memory manager (compaction step) only
- `tool-log/`, `traces/` — hooks only (append-only JSONL)
Workers never edit shared docs directly; they send envelopes (docs/A2A-PROTOCOL.md).

## 2. Locks
For the rare shared resource (e.g., a generated file two agents might touch):
- Acquire: atomically create `.cortex/state/locks/<resource>.lock` containing
  `{agent, pid, ts}`. Atomic create = `mkdir` or open with O_EXCL — never
  check-then-create.
- TTL: a lock older than 10 minutes is stale; the claimer logs the takeover
  to traces before proceeding.
- Never hold a lock across a model call; read, release, think, re-acquire.

## 3. Parallelism limits
Max concurrent subagents K is budget-bound, not fixed:
K = floor(TPM_available / r_agent), where r_agent is observed tokens/minute
per agent (from traces). Default cap K=4 until measured.

## 4. Independence test (required before any fan-out)
Parallelize subtasks only if ALL hold:
(a) disjoint write sets (files/objects), (b) no ordering dependency,
(c) each result is meaningful without the others' intermediate state.
If (a) fails: restructure into pipeline, or add a reducer that owns the merge.

## 5. Payoff test
T_par ~= T_seq*(1-f) + T_seq*f/K + C_merge + C_spawn*K,
where f = parallelizable fraction. Fan out only if T_par < 0.7*T_seq
(margin covers estimate error and merge conflicts). Apply the same test to
token cost: parallelism duplicates the T1/T2 context load K times.

## 6. Fan-in
Every parallel pattern has exactly ONE reducer agent that owns the merge.
Workers return contract summaries; the reducer resolves conflicts and is the
only writer of the merged artifact. Voting variant: the reducer tallies and
records dissent in DECISIONS.md.

## 7. Idempotency and retries
Tools must be safe to retry (idempotency keys on writes). Retry policy:
max 2 retries, exponential backoff with jitter, then escalate to the
orchestrator via an `error` envelope — never silently continue.
