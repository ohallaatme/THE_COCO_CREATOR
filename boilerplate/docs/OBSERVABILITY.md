# Observability and Evaluation

## Traces (append-only JSONL, written by hooks)
- traces/run.jsonl    {ts, agent, pattern, tokens_in, tokens_out, u}
- traces/gates.jsonl  gate events
- traces/tools.jsonl  {ts, agent, tool, args_digest, duration_ms, ok, out_tokens}

## Budget ledger
Per run, the orchestrator keeps a ledger in PLAN.md: tokens spent per agent
vs. plan. Compaction events log tokens before/after (healthy target: >70%
reduction at boundaries with flat eval scores).

## Evals (evals/)
tasks.jsonl holds fixed task briefs; run_evals.py replays them against
parameter variants and scores: task success, total tokens, turns, gate
violations. Tune ONE parameter at a time (design doc §8 table).
Regression rule: no AGENT.md, contract, or parameter change merges without
an eval run recorded in DECISIONS.md.
