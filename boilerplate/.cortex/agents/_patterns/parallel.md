# Pattern 4: Parallel (fan-out / fan-in)
Shape: orchestrator -> N identical-or-varied workers -> ONE reducer.
Use when: I >= 0.7 and CONCURRENCY.md §4 independence + §5 payoff tests pass.
Variant "sectioning": split by area (files, schemas, time ranges).
Variant "voting": same task to N workers, reducer tallies; use for
verification and high-stakes judgment, record dissent in DECISIONS.md.
Wiring: K <= budget-bound cap (§3). Each worker gets a token_budget in its
task envelope. Reducer is the only writer of the merged artifact and uses
the reviewer role by default.
