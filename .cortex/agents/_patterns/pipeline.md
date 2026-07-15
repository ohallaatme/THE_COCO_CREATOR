# Pattern 2: Pipeline (prompt chaining)
Shape: fixed stages A -> B -> C, each consumes the prior stage's contract.
Use when: S >= 0.7 (stages known up front) and stages are dependent (I < 0.5).
Wiring: orchestrator sends task envelope to stage 1; each stage's result
envelope becomes the next stage's task payload (pointers, not bulk).
Add a gate between stages where a stage's output is a write (docs/HITL.md).
Front matter stub per stage agent: copy a role agent; set retrieval budget
high for the first stage, history budget high for later stages.
Failure rule: a stage that cannot meet its contract sends error, not a
partial result — partials poison downstream stages silently.
