# The Feedback Loop

The framework improves by turning operational events into recorded verdicts,
and verdicts into eval cases. Ledger: `.cortex/state/feedback/feedback.jsonl`
(append-only JSONL). Tool: `.cortex/tools/feedback.py`. Report:
`.cortex/tools/report.py`.

## Sources
| source   | fed by                                                        |
|----------|---------------------------------------------------------------|
| human    | owner review of agent output, code review, gate decisions      |
| eval     | failures/regressions from `evals/run_evals.py` runs            |
| incident | things that went wrong in operation (see DECISIONS.md entries) |
| agent    | agent self-reports (failed approaches, surprising behavior)    |

## Schema
Feedback entry (`feedback.py add`):

```json
{"ts": "UTC ISO", "source": "human|eval|incident|agent",
 "subject": "short-slug", "verdict": "keep|fix|regress",
 "note": "what happened / why", "suggested_eval": false}
```

- **keep** — behavior is correct; pin it (often with a regression eval).
- **fix** — behavior was wrong and has been (or must be) corrected.
- **regress** — something that used to work broke.

Resolution record (`feedback.py resolve-eval --subject <slug>`): appends
`{"ts", "type": "eval_resolution", "subject", "resolves_ts", "note"}`
referencing the original entry. An entry with `suggested_eval: true` is
**open** until a later resolution record exists for its subject.

## The binding rule
Every `fix` or `regress` entry with `suggested_eval: true` MUST yield a case
in `evals/tasks.jsonl` before the next phase gate. This is how incidents feed
BUILD_PLAN 1.4's 20-brief target: eval briefs come from real work, and the
loop guarantees every confirmed failure mode becomes a permanent regression
check. Record the resolution with `resolve-eval` (note the case id).

## Surfacing
`report.py` (run with `--root <checkout>` for any checkout) prints per-tool
call counts and error rates, gate events by level and outcome, feedback
tallies by verdict, and the list of open suggested-evals. Check it at every
phase gate: the gate does not pass with open suggested-evals outstanding.

## Version control
Feedback events are runtime state: `.cortex/state/feedback/` is gitignored,
mirroring the traces policy (events live in logs, not source — see
DECISIONS.md 2026-07-12). The tools (`feedback.py`, `report.py`), this
contract, and the derived eval cases in `evals/tasks.jsonl` are committed —
that is how a verdict becomes durable.
