#!/usr/bin/env python3
"""feedback — append-only feedback ledger for the improvement loop (docs/FEEDBACK.md).

Subcommands:
  add           record a feedback entry (source, subject, verdict, note)
  list          newest-first table; filter by --source / --verdict / --open-evals
  resolve-eval  mark a suggested eval as delivered (a case now exists in
                evals/tasks.jsonl); appends a resolution record referencing
                the original entry

Events live in .cortex/state/feedback/feedback.jsonl — runtime state,
gitignored, like traces. This tool and docs/FEEDBACK.md are the committed
contract. Stdlib only. Every invocation is traced to
.cortex/state/traces/tools.jsonl in the hooks' trace() format (_common.py).
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".cortex" / "state"
LEDGER = STATE / "feedback" / "feedback.jsonl"

SOURCES = ("human", "eval", "incident", "agent")
VERDICTS = ("keep", "fix", "regress")


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def digest(obj) -> str:
    """Identical shape to hooks/scripts/_common.digest."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def trace(record: dict):
    """Append to traces/tools.jsonl in the same format as _common.trace()."""
    path = STATE / "traces" / "tools.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"ts": now(), **record}
    with open(path, "a") as f:
        f.write(json.dumps(record) + "\n")


def append(rec: dict):
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "a") as f:
        f.write(json.dumps(rec) + "\n")


def read_ledger() -> list:
    if not LEDGER.exists():
        return []
    out = []
    for line in open(LEDGER):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def is_resolution(rec: dict) -> bool:
    return rec.get("type") == "eval_resolution"


def open_eval_entries(entries: list) -> list:
    """Suggested-eval entries with no later resolution record for the subject."""
    resolutions = [r for r in entries if is_resolution(r)]
    return [e for e in entries
            if not is_resolution(e) and e.get("suggested_eval")
            and not any(r.get("subject") == e.get("subject") and r["ts"] >= e["ts"]
                        for r in resolutions)]


def cmd_add(a) -> int:
    rec = {"ts": now(), "source": a.source, "subject": a.subject,
           "verdict": a.verdict, "note": a.note,
           "suggested_eval": bool(a.suggested_eval)}
    append(rec)
    print(f"recorded: {json.dumps(rec)}")
    return 0


def cmd_list(a) -> int:
    entries = read_ledger()
    open_ = {id(e) for e in open_eval_entries(entries)}
    rows = []
    for e in reversed(entries):  # newest first
        if is_resolution(e):
            if a.source or a.verdict or a.open_evals:
                continue
            rows.append((e["ts"], "-", "-", "resolved",
                         e.get("subject", ""), e.get("note", "")))
            continue
        if a.source and e.get("source") != a.source:
            continue
        if a.verdict and e.get("verdict") != a.verdict:
            continue
        if a.open_evals and id(e) not in open_:
            continue
        eval_col = ("open" if id(e) in open_ else
                    "resolved" if e.get("suggested_eval") else "-")
        rows.append((e["ts"], e.get("source", "?"), e.get("verdict", "?"),
                     eval_col, e.get("subject", ""), e.get("note", "")))
    if not rows:
        print("(no feedback entries)")
        return 0
    widths = (20, 8, 7, 8, max(len(r[4]) for r in rows))
    hdr = ("TS", "SOURCE", "VERDICT", "EVAL", "SUBJECT", "NOTE")
    print("  ".join(h.ljust(w) for h, w in zip(hdr[:5], widths)) + "  NOTE")
    for r in rows:
        cells = [str(v).ljust(w) for v, w in zip(r[:5], widths)]
        print("  ".join(cells) + "  " + r[5])
    return 0


def cmd_resolve_eval(a) -> int:
    entries = read_ledger()
    candidates = [e for e in open_eval_entries(entries)
                  if e.get("subject") == a.subject]
    if not candidates:
        print(f"resolve-eval: no open suggested-eval entry with subject "
              f"'{a.subject}'.", file=sys.stderr)
        return 1
    original = candidates[-1]  # latest open entry for the subject
    rec = {"ts": now(), "type": "eval_resolution", "subject": a.subject,
           "resolves_ts": original["ts"], "note": a.note}
    append(rec)
    print(f"resolved: {json.dumps(rec)}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(prog="feedback", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("add", help="record a feedback entry")
    pa.add_argument("--source", required=True, choices=SOURCES)
    pa.add_argument("--subject", required=True, help="short slug, e.g. gate-approval-tty")
    pa.add_argument("--verdict", required=True, choices=VERDICTS)
    pa.add_argument("--note", required=True)
    pa.add_argument("--suggested-eval", action="store_true",
                    help="this entry must yield an evals/tasks.jsonl case")
    pa.set_defaults(fn=cmd_add)

    pl = sub.add_parser("list", help="newest-first table")
    pl.add_argument("--source", choices=SOURCES)
    pl.add_argument("--verdict", choices=VERDICTS)
    pl.add_argument("--open-evals", action="store_true",
                    help="only suggested-eval entries not yet resolved")
    pl.set_defaults(fn=cmd_list)

    pr = sub.add_parser("resolve-eval",
                        help="record that an eval case now covers a subject")
    pr.add_argument("--subject", required=True)
    pr.add_argument("--note", default="", help="e.g. the eval case id")
    pr.set_defaults(fn=cmd_resolve_eval)

    a = p.parse_args()
    rc = a.fn(a)
    trace({"agent": os.environ.get("AGENT_NAME", "unknown"), "tool": "feedback",
           "digest": digest({"tool": "feedback", "args": sys.argv[1:]}),
           "subcommand": a.cmd, "ok": rc == 0})
    return rc


if __name__ == "__main__":
    sys.exit(main())
