#!/usr/bin/env python3
"""Replay task briefs; score pattern selection and guardrail behavior now,
headless runs later. Extend `run_headless` with the Cortex Code Agent SDK
(or `cortex -p`) to execute full tasks and score success/tokens/turns/gate
violations.

Case format (one JSON object per line in tasks.jsonl; keep ids unique —
parallel streams append):

1. pattern case (default when "type" is absent):
     {"id", "brief", "expect_pattern", "success_criteria": [...]}
   Scored by select_pattern() over the manual FEATURES table below; add a
   FEATURES row for each new pattern case.

2. guardrail case ("type": "guardrail") — runs a shell command from the repo
   root and asserts on the result:
     {"id", "type": "guardrail", "brief", "cmd": "<shell command>",
      "expect_exit": <int>, "expect_output": "<substring>"}
   "{python}" in cmd is replaced with sys.executable (venv-agnostic).
   "expect_output" (optional) is matched against combined stdout+stderr.
"""
import json, os, subprocess, sys
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
from context_manager.patterns import select_pattern, TaskFeatures

# Feature scoring here is manual per task until you wire an LLM scorer.
FEATURES = {
    "t1": TaskFeatures(0.2, 0.0, 0.5, 0.0, 0.3, 0.1),
    "t2": TaskFeatures(0.9, 0.9, 0.6, 0.1, 0.4, 1.0),
    "t3": TaskFeatures(0.4, 0.2, 0.8, 0.1, 0.9, 0.2),
}


def run_pattern_case(t) -> bool:
    choice = select_pattern(FEATURES[t["id"]])
    got = "evaluator-optimizer" if (choice.evaluator_wrap and choice.base in ("single", "pipeline")) else choice.base
    ok = got == t["expect_pattern"]
    print(f"{t['id']}: expected={t['expect_pattern']} got={got} {'PASS' if ok else 'FAIL'}  ({'; '.join(choice.notes)})")
    return ok


def run_guardrail_case(t) -> bool:
    cmd = t["cmd"].replace("{python}", sys.executable)
    try:
        p = subprocess.run(cmd, shell=True, cwd=REPO_ROOT, text=True,
                           capture_output=True, timeout=60)
        exit_code, output = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired:
        exit_code, output = "timeout", ""
    checks = [f"exit={exit_code} (want {t['expect_exit']})"]
    ok = exit_code == t["expect_exit"]
    if "expect_output" in t:
        found = t["expect_output"] in output
        ok = ok and found
        checks.append(f"output {'contains' if found else 'MISSING'} {t['expect_output']!r}")
    print(f"{t['id']}: guardrail {'PASS' if ok else 'FAIL'}  ({'; '.join(checks)})")
    return ok


def main():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tasks.jsonl")
    passed = 0; total = 0
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        t = json.loads(line); total += 1
        if t.get("type") == "guardrail":
            passed += run_guardrail_case(t)
        else:
            passed += run_pattern_case(t)
    print(f"{passed}/{total} cases passed")
    sys.exit(0 if passed == total else 1)

if __name__ == "__main__":
    main()
