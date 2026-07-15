# Skill: pattern-select
## Description
Select the agentic pattern for a task before any work begins. Invoke as
$pattern-select <task description>.
## Behavior
1. Score the six features D, I, S, A, Q, B (0-1), naming each feature in full
   (decomposability, independence, structure, ambiguity, quality-criticality,
   breadth) with a one-line justification AND the calculation behind every
   score — the arithmetic or counting-and-deductions that produced the number
   (see .cortex/skills/team-brief/SKILL.md requirement 1).
2. Walk the decision tree in docs/PATTERNS.md in full sentences — each step
   states the feature name, score, threshold, and what the comparison decides
   (never bare notation); state the selected pattern and any composition
   (router front, evaluator wrap, hierarchical promotion).
3. Apply the CONCURRENCY.md payoff test if parallel was selected; downgrade
   to sequential if it fails.
4. Write pattern + scores + calculations + justifications to
   .cortex/state/PLAN.md and stop. Do not begin the task in the same turn.
5. When the selection feeds an initial execution plan for owner approval,
   present that plan per $team-brief (.cortex/skills/team-brief/SKILL.md) —
   including the execution-DAG diagram written to .cortex/state/EXECUTION_PLAN.md
   with a per-agent model column (the specific model optimized for each task,
   or the model combination) — before stopping for the gate.
## Constraints
Tie-breaks favor the simpler pattern. Never select blackboard without a
DECISIONS.md justification.
