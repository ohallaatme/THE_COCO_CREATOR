# Pattern 5: Orchestrator-workers
Shape: orchestrator decomposes dynamically at runtime, dispatches to role
agents, integrates results, repeats.
Use when: decomposable (D >= 0.5) but structure unknown until work is seen —
the default for open-ended engineering tasks.
Wiring: this is the seeded orchestrator's native mode. Each dispatch cycle:
update PLAN.md; apply delegation test; dispatch; on results, re-plan.
Guard: cap re-plan cycles (default 5) — unbounded re-planning is the
signature failure mode; escalate to human at the cap.
