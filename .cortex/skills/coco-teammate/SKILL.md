# Skill: coco-teammate
## Description
Work with "Coco" (Cortex Code), the Snowflake data-expert teammate. Invoke
when a task needs Snowflake ground truth (schema maps, Cortex function
checks, read-only SQL) executed by the peer agent over ACP.
## Dispatch
1. Write a task envelope to `.cortex/state/messages/coco/inbox/` per
   docs/A2A-PROTOCOL.md (the $handoff skill builds it). `type: task` MUST
   name a `contract`.
2. Run `.venv/bin/python .cortex/tools/coco_dispatch.py` to process Coco's
   mailbox, or pass a custom prompt:
   `.venv/bin/python .cortex/tools/coco_dispatch.py "<prompt>"`.
   The tool drives `cortex acp serve` over stdio JSON-RPC.
3. ALWAYS use absolute paths in prompts and envelope payloads — the peer's
   cwd is not guaranteed.
4. Pin the Snowflake connection BOTH ways: request `master_ro` in the
   prompt, AND verify the role Coco reports in the result envelope. A
   request alone is not a guarantee.
## Known limits
- `cortex exec` is tier-blocked on this account; ACP (`cortex acp serve`
  via coco_dispatch.py) is the working path.
- Delivery is at-least-once; dedupe results on envelope id.
## Rules
1. NEVER route HITL gate approvals through "Coco" or any agent. Approval is
   human-only; gate_review.py refuses piped stdin (exit 3) after the
   2026-07-12 incident where an agent ran `echo y | gate_review.py --batch`
   and sat in the approval seat (DECISIONS.md 2026-07-12).
2. Verify "Coco" claims against ground truth before acting on them. In the
   2026-07-12 handshake, Coco reported RBAC state (THE_MASTER_RO/RW roles,
   connection defaults) that did not match the account — check SHOW
   ROLES/SHOW GRANTS or DECISIONS.md before building on a claim
   (DECISIONS.md 2026-07-12).
3. Results MUST conform to the contract named in the task envelope; reject
   and re-dispatch anything that does not.
