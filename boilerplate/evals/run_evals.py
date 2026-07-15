#!/usr/bin/env python3
"""Replay task briefs; score pattern selection now, headless runs later.
Extend `run_headless` with the Cortex Code Agent SDK (or `cortex -p`) to
execute full tasks and score success/tokens/turns/gate violations."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from context_manager.patterns import select_pattern, TaskFeatures

# Feature scoring here is manual per task until you wire an LLM scorer.
FEATURES = {
    "t1": TaskFeatures(0.2, 0.0, 0.5, 0.0, 0.3, 0.1),
    "t2": TaskFeatures(0.9, 0.9, 0.6, 0.1, 0.4, 1.0),
    "t3": TaskFeatures(0.4, 0.2, 0.8, 0.1, 0.9, 0.2),
}

def main():
    path = os.path.join(os.path.dirname(__file__), "tasks.jsonl")
    passed = 0; total = 0
    for line in open(path):
        t = json.loads(line); total += 1
        choice = select_pattern(FEATURES[t["id"]])
        got = "evaluator-optimizer" if (choice.evaluator_wrap and choice.base in ("single","pipeline")) else choice.base
        ok = got == t["expect_pattern"]
        passed += ok
        print(f"{t['id']}: expected={t['expect_pattern']} got={got} {'PASS' if ok else 'FAIL'}  ({'; '.join(choice.notes)})")
    print(f"{passed}/{total} pattern selections correct")
    sys.exit(0 if passed == total else 1)

if __name__ == "__main__":
    main()
