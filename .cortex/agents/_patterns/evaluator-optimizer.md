# Pattern 6: Evaluator-optimizer
Shape: producer (builder) <-> critic (reviewer) loop until pass or budget out.
Use when: Q >= 0.7 — a checkable rubric exists and iteration measurably helps
(writing, complex SQL, migration scripts).
Wiring: task envelope to builder carries the rubric; builder result goes to
reviewer; reviewer verdict "deny" returns findings to builder as a new task
(same correlation chain). Loop caps: max 3 iterations OR token_budget
exhausted, whichever first. Reviewer verdicts are binding — the builder does
not argue with the critic; disagreement escalates to the orchestrator.
