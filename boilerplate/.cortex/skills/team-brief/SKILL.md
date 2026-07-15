# Skill: team-brief
## Description
Present the initial execution plan (the TEAM BRIEF) for owner approval after
$pattern-select and before any work executes. Invoke as $team-brief once a
pattern is selected. Owner standard (2026-07-13): a brief missing any
required component below is incomplete and must not be presented.
## Behavior (all five components are REQUIRED)
1. Feature-score table WITH a calculation column. Every score shows the
   arithmetic or the counting-and-deductions behind it: start from what a
   perfect 1.0 would mean for that feature, then subtract for each concrete
   way the task falls short (e.g. "0 shared write paths across all 6 pairs
   of 4 workstreams = 1.0, minus 0.2 for the single shared join point at
   the reducer = 0.8"). Scores without derivations are not reviewable.
2. Decision-tree walk in full sentences. Each step states the feature name,
   its score, the threshold, and what the comparison decides — for example
   "independence scored 0.8, above the 0.7 bar for fanning out in parallel,
   so the parallel pattern is selected" — never bare notation like
   "I=0.8 >= 0.7 -> parallel".
3. A diagram of the execution DAG (directed acyclic graph: steps as nodes,
   dependencies as arrows, no loops). Every agent/worktree is a node with
   its branch and write set; fan-out and fan-in are drawn as arrows; human
   gates are visually distinct nodes. Render it graphically where the client
   supports inline visuals AND always write it as a durable artifact at
   .cortex/state/EXECUTION_PLAN.md — the text DAG plus a per-agent table
   whose columns are: agent/node, branch, write set, and model. The model
   column names, for each agent, either the single model chosen and the
   one-line reason it is optimized for that task (e.g. "Opus-class — quality-
   critical orchestration") OR the combination of models when the node uses
   more than one (e.g. "Opus-class orchestrator directing Sonnet-class fan-out
   workers"). Also populate the instance dashboard's execution graph with the
   same DAG. .cortex/state/PLAN.md keeps the pattern + scores; EXECUTION_PLAN.md
   is the always-present DAG-and-agents artifact.
4. Inline definitions everywhere. Every acronym, symbol, and formula
   variable is defined at its point of use — "EAI (External Access
   Integration)", "section 5 of docs/CONCURRENCY.md" rather than "§5",
   every payoff-test variable named in the sentence that uses it.
5. Who / how / human-in-the-loop. Per task: the subagent that completes it,
   the specific model optimized for its task (or the model combination, matching
   the model column of the EXECUTION_PLAN.md per-agent table in component 3),
   its worktree/branch, and its write set. The communication plan: envelopes,
   mailboxes, summary contracts, single-writer rule. Every human gate the plan
   will hit and where results land (PLAN.md status, EXECUTION_PLAN.md,
   DECISIONS.md, final report). End with: "Reply 'approved' (or amend) —
   nothing executes until you do." and STOP.
## Constraints
No work executes before owner approval. The brief must be readable
standalone: the owner never cross-references a legend, an earlier table, or
another document to decode any line.
