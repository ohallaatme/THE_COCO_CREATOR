# Pattern Library and Selection Rubric

No single topology is canned in. The framework selects a pattern per task.
Patterns compose: a router can front a pipeline; evaluator-optimizer can wrap
any producer; orchestrator-workers can spawn a hierarchical level.

## The eight seeded patterns

| # | Pattern | Shape | Use when |
|---|---|---|---|
| 1 | single | one agent, no decomposition | task fits one window, one skill set |
| 2 | pipeline | fixed stages A -> B -> C | stages known in advance, each depends on prior |
| 3 | router | classifier -> one specialist | inputs fall into distinct classes needing different handling |
| 4 | parallel | fan-out N workers -> fan-in reducer | subtasks independent (disjoint write sets); "voting" variant for verification |
| 5 | orchestrator-workers | dynamic decomposition at runtime | decomposable but structure unknown until seen |
| 6 | evaluator-optimizer | producer <-> critic loop | output quality is checkable against a rubric and worth iterations |
| 7 | hierarchical | orchestrators spawning orchestrators | breadth large AND subtasks themselves decompose |
| 8 | blackboard | agents read/write shared state opportunistically | long-horizon, many contributors, no fixed control flow |

Templates for each live in `.cortex/agents/_patterns/<name>.md` with wiring
instructions and AGENT.md front-matter stubs.

## Decision procedure (deterministic first pass)

Score six task features, 0-1 each:

- D  decomposability: can it split into subtasks at all?
- I  independence: do subtasks share no write set / no ordering?
- S  structure: are the stages known before starting?
- A  ambiguity: does the input need classifying before handling?
- Q  quality-criticality: is there a checkable rubric worth iterating against?
- B  breadth: number of subtasks (normalize: B>=8 -> 1.0)

Decision tree:

1. D < 0.3            -> **single**   (wrap with 6 if Q >= 0.7)
2. A >= 0.7           -> put a **router** in front of whatever the rest selects
3. S >= 0.7 and I<0.5 -> **pipeline**
4. I >= 0.7           -> **parallel** (voting variant if the goal is verification)
5. else               -> **orchestrator-workers**
6. Q >= 0.7           -> wrap the producing stage in **evaluator-optimizer**
7. B >= 0.8 and subtask D >= 0.5 -> promote to **hierarchical**
8. horizon > 1 session and contributors > 3 -> add **blackboard** state

Tie-breaks favor the simpler pattern: complexity must pay for itself
(see docs/CONCURRENCY.md section 5 for the parallelization payoff test).

`context_manager/patterns.py` implements a scored version of this rubric for
programmatic use (Agent SDK); `$pattern-select` is the in-chat skill version.
Record the selected pattern and feature scores in `.cortex/state/PLAN.md`.
