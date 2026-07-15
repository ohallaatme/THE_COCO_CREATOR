# Pattern 8: Blackboard
Shape: agents opportunistically read/write shared state (.cortex/state/) with
no fixed control flow; a monitor agent watches for completion conditions.
Use when: horizon spans sessions, contributors > 3, and control flow cannot
be fixed in advance (long-running migration, incident response).
Wiring: the blackboard IS the state directory — PLAN.md (goals), open
questions file, memory/. Strict single-writer + envelope rules still apply;
"opportunistic" describes reading, never writing.
This is the highest-coordination-cost pattern; require explicit justification
in DECISIONS.md before selecting it.
