# Pattern 7: Hierarchical
Shape: orchestrator spawns sub-orchestrators, each running its own pattern
over a subtree.
Use when: B >= 0.8 AND subtasks are themselves decomposable (subtask D >= 0.5)
— e.g., "migrate every dashboard in three workspaces."
Wiring: each sub-orchestrator gets a scoped PLAN section and a hard
token_budget; summaries roll up through orchestrator-summary contracts.
Depth cap: 2 levels. Beyond that, coordination overhead and summary lossage
dominate — restructure as sequential batches instead.
