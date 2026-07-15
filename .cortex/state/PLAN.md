# Plan (owner: orchestrator)

## COMPLETE: genesis — spawn of the open runtime-agnostic edition (2026-07-14)
Objective (verbatim): create THE_COCO_CREATOR, which has the generic open
source files and no direct Claude/Anthropic file references, plug-and-play
with any AI coding assistant (Cursor, Claude Code, ...) and toward what works
best with Cortex Code "Coco"; framework name "Geppetto" shown first and
prominent, in quotes.
Pattern: **pipeline** (no composition). Scores: D (decomposability) = 0.8
(six enumerated subtasks, minus 0.2 for shared write sets across the wizard/
templates/tests); I (independence) = 0.2 (strictly ordered spine, shared
files); S (structure) = 0.9 (stages enumerated in advance); A (ambiguity) =
0.1 (owner pre-decided all design points); Q (quality-criticality) = 0.5
(mechanical exit checks: 66 unit tests, three per-project-type wizard
rehearsals, byte-identical template regeneration, audit grep vs allowlist);
B (breadth) = 6 subtasks / 8 = 0.75. Tree: decomposability 0.8 is above the
0.3 floor, so not single; structure 0.9 is above the 0.7 bar while
independence 0.2 is below the 0.5 bar, so pipeline; no wrapper threshold
(0.7 / 0.7 / 0.8) is met. Executed in the origin repo's session; this repo's
first entry records the outcome. Origin: THE_CREATOR @ b6945fd.
What changed from origin: AGENT.md is the canonical entry point (zero files
named CLAUDE.md, no .claude/ directory — runtime adapters are user-created
per docs/RUNTIMES.md; .cursorrules ships for Cursor); all runtime prose
genericized ("your AI coding assistant" + Cortex Code "Coco"); "Geppetto"
retitled first-and-prominent with deployment name THE_COCO_CREATOR; MODEL
GUIDANCE de-branded to capability tiers; harness executor configurable via
AGENT_CLI env var; wizard project types coding (default) | coco (alias:
snowflake) | combined with relevant-files-only emission; Anthropic citations
kept for agentic-design lineage (docs/ALGORITHMS.md, docs/DESIGN.md,
dashboard principles panels).

## Work items
| id | agent | status | budget (tok) | actual |
|---|---|---|---|---|
| next: persona-sprite MCP + dashboard About-me chapter plate | orchestrator+builder | PLANNED (first PR of this repo) | — | — |
| proposed (owner call): mechanical plan-mode gate — a PreToolUse hook matching the plan-approval tool that exits 2 when the plan file lacks the score-table / execution-DAG markers (side-chat finding 2026-07-14: the runtime's native plan mode is not bound by the kickoff mandate; the AGENT.md PLANNING STANDARD is the convention half, this hook is the mechanical half) | owner + builder | PROPOSED | — | — |

## Ledger notes
- 2026-07-14: repo created from THE_CREATOR @ b6945fd via git archive
  (tracked files only); Cortex Code local session state (cortex/) excluded.
