# Human-in-the-Loop (HITL) Gates

## Gate levels
| Level | Meaning | Mechanism |
|---|---|---|
| G0 auto | proceed, log | trace entry only |
| G1 notify | proceed, surface to human | trace + line in run summary |
| G2 approve | block until one human approval | approval-file protocol below |
| G3 dual | block until two approvals | two distinct approver ids |

## Default policy (edit per project; enforced by hooks/scripts/pre_tool_gate.py)
| Action class | Gate |
|---|---|
| read-only (SELECT, read_file, grep, list) | G0 |
| workspace writes inside the repo | G1 |
| schema/DDL, DML on shared objects | G2 |
| deploys, grants/RBAC changes, cost above threshold | G3 |
| anything on the `never` list (drop prod, secrets access) | hard deny |

## Approval-file protocol
1. The pre-tool hook evaluates the pending tool call against `gates.policy.json`.
2. On G2/G3 it writes `.cortex/state/gates/<id>.pending.json`
   {id, ts, agent, tool, args_digest, rationale, level} and blocks (exit 2).
3. A human renames it to `<id>.approved.json`, adding {approver, ts}
   (two approver entries for G3), or to `<id>.denied.json` with a reason.
4. The agent re-attempts the identical call; the hook verifies args_digest
   matches the approval — approvals are call-specific, never blanket.
5. Every gate event appends to `.cortex/state/traces/gates.jsonl`.

Platform alignment: prefer Cortex Code plan mode for G2-heavy work — confirm
each step explicitly rather than letting the agent run to completion unattended.
