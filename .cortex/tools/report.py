#!/usr/bin/env python3
"""report — ledger report over .cortex/state/traces/*.jsonl + feedback.jsonl.

Sections: per-tool call counts and error rates, gate events by level and
outcome, feedback tallies by verdict, open suggested-evals.

Usage: python3 .cortex/tools/report.py [--root <checkout>]
Read-only. Runs cleanly with zero/missing trace files. Color only on a TTY.
Stdlib only.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Team palette (ANSI-256 approximations of the hex colors). Canonical source:
# .cortex/team/TEAM.md (owned by the W3 stream) — keep these in sync with it.
AMBER = 214   # Geppetto  #E8A33D — section headers
CORAL = 173   # Coder     #E06C4F — errors, regress, denied
TEAL = 30     # Coco      #2E8B8B — feedback
SKY = 68      # Explorer  #4F86C6 — counts, open items
VIOLET = 97   # Reviewer  #7C5CBF — gate levels
GREEN = 71    # Builder   #4C9A6A — ok, keep, approved

USE_COLOR = sys.stdout.isatty()


def c(text, code, bold=False):
    if not USE_COLOR:
        return str(text)
    prefix = "\x1b[1m" if bold else ""
    return f"{prefix}\x1b[38;5;{code}m{text}\x1b[0m"


def header(title):
    print()
    print(c(f"== {title} ==", AMBER, bold=True))


def load_jsonl(path: Path) -> list:
    """Tolerant reader: missing file -> [], bad lines skipped."""
    if not path.exists():
        return []
    out = []
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def is_error(rec: dict) -> bool:
    """Both trace shapes: hooks write {"ok": bool}, sql_tools writes {"status"}."""
    return rec.get("ok") is False or rec.get("status") == "error"


def report_tools(traces_dir: Path):
    header("Tool calls (traces/tools.jsonl)")
    recs = load_jsonl(traces_dir / "tools.jsonl")
    if not recs:
        print("(no tool traces)")
        return
    calls = Counter()
    errors = Counter()
    for r in recs:
        tool = r.get("tool", "unknown")
        calls[tool] += 1
        if is_error(r):
            errors[tool] += 1
    width = max(len(t) for t in calls)
    print(f"{'TOOL'.ljust(width)}  {'CALLS':>5}  {'ERRORS':>6}  ERROR RATE")
    for tool, n in calls.most_common():
        e = errors[tool]
        rate = f"{e / n:6.1%}"
        rate = c(rate, CORAL) if e else c(rate, GREEN)
        print(f"{tool.ljust(width)}  {c(f'{n:>5}', SKY)}  {e:>6}  {rate}")
    total_e = sum(errors.values())
    print(f"{'TOTAL'.ljust(width)}  {sum(calls.values()):>5}  {total_e:>6}")


def gate_outcome(rec: dict, gates_dir: Path) -> str:
    level = rec.get("level", "?")
    if level == "NEVER":
        return "denied"
    if level in ("G0", "G1"):
        return "allowed"
    d = rec.get("digest", "")
    for outcome in ("approved", "denied", "pending"):
        if (gates_dir / f"{d}.{outcome}.json").exists():
            return outcome
    return "no-artifact"  # gate file consumed/cleaned, or traced by a tool that exited


def report_gates(traces_dir: Path, gates_dir: Path):
    header("Gate events (traces/gates.jsonl)")
    recs = load_jsonl(traces_dir / "gates.jsonl")
    if not recs:
        print("(no gate traces)")
        return
    table = defaultdict(Counter)
    for r in recs:
        table[r.get("level", "?")][gate_outcome(r, gates_dir)] += 1
    for level in sorted(table):
        outcomes = ", ".join(
            f"{c(o, GREEN if o in ('allowed', 'approved') else CORAL if o == 'denied' else SKY)}={n}"
            for o, n in table[level].most_common())
        print(f"{c(level.ljust(6), VIOLET)}  {sum(table[level].values()):>4} events   {outcomes}")


def report_other_traces(traces_dir: Path):
    others = sorted(p for p in traces_dir.glob("*.jsonl")
                    if p.name not in ("tools.jsonl", "gates.jsonl")) if traces_dir.is_dir() else []
    if not others:
        return
    header("Other trace files")
    for p in others:
        print(f"traces/{p.name}: {c(len(load_jsonl(p)), SKY)} records")


def report_feedback(state_dir: Path):
    header("Feedback (feedback/feedback.jsonl)")
    entries = load_jsonl(state_dir / "feedback" / "feedback.jsonl")
    if not entries:
        print("(no feedback entries)")
        return
    resolutions = [r for r in entries if r.get("type") == "eval_resolution"]
    adds = [e for e in entries if e.get("type") != "eval_resolution"]
    tally = Counter(e.get("verdict", "?") for e in adds)
    verdict_color = {"keep": GREEN, "fix": AMBER, "regress": CORAL}
    tallies = "  ".join(f"{c(v, verdict_color.get(v, TEAL))}={n}"
                        for v, n in tally.most_common())
    print(f"{len(adds)} entries ({tallies}), {len(resolutions)} eval resolution(s)")

    open_ = [e for e in adds if e.get("suggested_eval")
             and not any(r.get("subject") == e.get("subject") and r["ts"] >= e["ts"]
                         for r in resolutions)]
    print()
    if not open_:
        print(c("Open suggested-evals: none", GREEN))
        return
    print(c(f"Open suggested-evals ({len(open_)}) — each MUST yield an "
            f"evals/tasks.jsonl case before the next phase gate (docs/FEEDBACK.md):", TEAL, bold=True))
    for e in open_:
        note = e.get("note", "")
        note = note if len(note) <= 100 else note[:97] + "..."
        print(f"  {c(e.get('subject', '?'), SKY, bold=True)}  "
              f"[{e.get('ts', '')} {e.get('source', '?')}/{e.get('verdict', '?')}]  {note}")


def main():
    p = argparse.ArgumentParser(prog="report", description=__doc__.splitlines()[0])
    p.add_argument("--root", default=".", help="checkout to report on (default: .)")
    a = p.parse_args()
    root = Path(a.root).resolve()
    state = root / ".cortex" / "state"
    if not state.is_dir():
        print(f"report: {state} not found — is {root} a framework checkout?",
              file=sys.stderr)
        return 1
    print(c(f"Ledger report — {root}", TEAL, bold=True))
    traces = state / "traces"
    report_tools(traces)
    report_gates(traces, state / "gates")
    report_other_traces(traces)
    report_feedback(state)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
