# Pattern 3: Router
Shape: lightweight classifier agent -> exactly one specialist.
Use when: A >= 0.7 — inputs fall into distinct classes needing different
handling (e.g., bug vs. feature vs. data question).
Wiring: router AGENT.md has tools: allow [] (classification only), a small
window_target (0.3), and a routing table in its body mapping class ->
specialist name + contract. It emits one task envelope and is done.
Keep specialist descriptions sharp — the router's accuracy is bounded by how
distinguishable the descriptions are.
