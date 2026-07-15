# Skill: compaction
## Description
Rewrite conversation history into the anchored skeleton at a safe boundary.
Invoke when the compaction hook arms (u >= u_high) AND a subtask just
resolved / a tool loop converged / the plan advanced. Never mid-derivation,
mid-edit, or while stuck.
## Skeleton (all sections mandatory)
- Objective: VERBATIM from the original task brief. Never re-summarize the goal.
- State: files/objects touched; current values of key variables.
- Decisions made: one line + rationale each.
- Failed approaches: so they are not retried. Candidates for memory promotion.
- Open questions.
- Next step.
## Rules
Tool results older than the last boundary become one-line stubs with a
pointer to .cortex/state/tool-log/. Target post-compaction utilization u_low
from AGENT.md. Log tokens before/after to traces/run.jsonl.
