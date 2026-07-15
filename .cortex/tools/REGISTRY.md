# Tool Standards and Registry
Standards (every custom tool):
1. Name states the action and the privilege: run_sql_readonly vs run_sql_write.
2. Idempotent writes (idempotency key param) — required for retry policy.
3. Timeout declared; default 60s. Long jobs return a handle, not a wait.
4. Output cap ~2k tokens: truncate + write full output to state/tool-log/ and
   return the pointer. Oversized tool results are the top context polluter.
5. No two tools with overlapping ambiguous purposes — near-duplicates burn
   turns on tool choice. Prefer one parameterized tool.
6. Every tool call is traced by the post-tool hook (args digest, not raw args).
Registry (fill in as you add):
| tool | privilege | gate class | owner | implementation |
|---|---|---|---|---|
| run_sql_readonly | read | G0 | platform | `.venv/bin/python .cortex/tools/run_sql_readonly "<stmt>"` |
| run_sql_write | write | G2 | platform | `.venv/bin/python .cortex/tools/run_sql_write "<stmt>" --key <idempotency-key> [--rationale "..."]` |
| coco_dispatch | agent invocation (work only, never gate approvals) | G1 | platform | `.venv/bin/python .cortex/tools/coco_dispatch.py ["<prompt>"]` — drives Cortex Code via `cortex acp serve`; default prompt processes coco's A2A mailbox |
| gate_review | human-side approval UI (not agent-callable: refuses non-TTY stdin) | n/a | human | `python3 .cortex/tools/gate_review.py [--batch]` |
| feedback | append to local feedback ledger | G0 | platform | `python3 .cortex/tools/feedback.py {add,list,resolve-eval} ...` (docs/FEEDBACK.md) |
| report | read-only ledger report | G0 | platform | `python3 .cortex/tools/report.py [--root <checkout>]` |
| packaging builders | read (build-only) | G0 for building; G2-G3 for any deploy of outputs | platform | `python3 packaging/build_plugin.py` / `python3 packaging/build_native_app.py` — build Snowflake distribution artifacts into gitignored dist/; never deploy (packaging/README.md) |

Implementation notes (wired 2026-07-11, shared module `.cortex/tools/sql_tools.py`):
- Connection: `connections.toml` at repo root (0600, gitignored), section
  `[default]`, account GITHCOL-EU29789, authenticator oauth_authorization_code
  (browser flow; token cached via client_store_temporary_credential).
- run_sql_readonly accepts only SELECT / SHOW / DESCRIBE / DESC / EXPLAIN /
  LIST / WITH as the first keyword; one statement per call.
- run_sql_write self-enforces the G2 approval-file protocol (docs/HITL.md)
  because the harness PreToolUse hook sees only "Bash": it computes the same
  args digest as pre_tool_gate.py, writes `.cortex/state/gates/<d>.pending.json`,
  and exits 2 until a human renames it to `<d>.approved.json`. Approvals are
  call-specific. `--key` is the mandatory idempotency key (standard #2);
  successfully executed keys are skipped on retry via
  `.cortex/state/tool-log/idempotency.jsonl`.
- `DROP DATABASE` / `DROP ACCOUNT` SQL is hard-denied (never list).
- Timeout 60s default (standard #3); stdout capped ~2k tokens with full
  result written to `.cortex/state/tool-log/` and returned as a pointer
  (standard #4); every call traced to `.cortex/state/traces/tools.jsonl`
  and gate events to `traces/gates.jsonl` (standard #6).
