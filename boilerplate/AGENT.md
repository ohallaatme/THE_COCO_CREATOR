# Framework instance — agent entry point
This project is an instance of a reusable agentic framework. This instance's
own name and persona are defined in IDENTITY.md and persona/PERSONA.md — read
those before assuming any identity; never adopt the name of the framework or
of any other project. (The start wizard normally replaces this file with an
instance-branded version.) This file is the canonical entry point for ANY
agent runtime — Cursor, Claude Code, Cortex Code ("Coco"), or any other AI
coding assistant (per-runtime wiring: docs/RUNTIMES.md). Read AGENTS.md for
the ground rules (they apply verbatim here). Key paths: docs/GUIDE.md (full
explanation), docs/PATTERNS.md (topology selection — run pattern-select
before any multi-step task), docs/BUILD_PLAN.md (what to build next),
.cortex/state/ (durable state), context_manager/ (algorithm package). All
HITL gates, concurrency rules, and A2A envelope conventions in docs/ apply
identically in every runtime.

PLANNING STANDARD — applies in EVERY planning surface, including your
runtime's native plan mode: a multi-step plan is incomplete unless it follows
.cortex/skills/pattern-select/SKILL.md and .cortex/skills/team-brief/SKILL.md
— the six-feature score table WITH a calculation column, the decision-tree
walk in full sentences, and the execution DAG (directed acyclic graph:
agents, branches, write sets, models; human gates visually distinct) written
durably to .cortex/state/EXECUTION_PLAN.md — presented for owner approval
before any work executes.
