# Pattern 1: Single agent
Shape: one agent, whole task. Use when: D < 0.3 (not usefully decomposable),
fits one window at target utilization, one skill set.
Wiring: pick the closest role agent (builder for changes, explorer for
questions). No envelopes needed. Wrap with evaluator-optimizer if Q >= 0.7.
Anti-pattern: spawning subagents for a task a single window handles — the
spawn overhead and summary lossage cost more than they save.
