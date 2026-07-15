#!/usr/bin/env python3
"""Human-side gate reviewer (docs/HITL.md approval-file protocol).

Run this YOURSELF in a terminal — it is the human half of the protocol:
    python3 .cortex/tools/gate_review.py            # one gate at a time
    python3 .cortex/tools/gate_review.py --batch    # list first, then choose

Approvals accumulate: a G3 gate needs TWO approver entries and pauses after
the first, showing who it is waiting on. The same person may add the second
entry (solo-operator ritual, DECISIONS.md 2026-07-11) but must explicitly
confirm doing so on a separate pass. Only when the required count is reached
does the file flip from .pending.json to .approved.json (which is what
run_sql_write checks). No Snowflake connection needed here.
"""
import json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATES = ROOT / ".cortex" / "state" / "gates"

TTY = sys.stdout.isatty()


def c(code, s):
    return f"\033[38;5;{code}m{s}\033[0m" if TTY else s


def bold(s):
    return f"\033[1m{s}\033[0m" if TTY else s


def dim(s):
    return f"\033[2m{s}\033[0m" if TTY else s


# Team palette (TEAM.md): amber 214, coral 173, teal 30, sky 68, violet 97, green 71
LEVEL_COLOR = {"G2": 214, "G3": 173}
OK, WAIT, DENY = 71, 68, 173
RULE = dim("─" * 72)


def load(path):
    return json.load(open(path))


def needed(rec):
    return 2 if rec.get("level") == "G3" else 1


def badge(rec):
    lv = rec.get("level", "G2")
    return c(LEVEL_COLOR.get(lv, 214), f"[{lv}]")


def status_line(rec):
    have = len(rec.get("approvers", []))
    need = needed(rec)
    if have == 0:
        return c(WAIT, f"◌ 0/{need} approvals")
    who = ", ".join(rec["approvers"])
    if have < need:
        return c(WAIT, f"◐ {have}/{need} approvals ") + dim(f"(by {who}) — waiting on a second approver")
    return c(OK, f"● {have}/{need} approvals (by {who})")


def show(rec, idx=None, total=None):
    head = f"gate {idx}/{total}  " if idx else ""
    print(RULE)
    print(f"{badge(rec)} {bold(head + rec['id'])}  {dim('tool=' + str(rec.get('tool')))}")
    print(f"  {bold('statement')}  {rec.get('statement', '(none)')}")
    print(f"  {bold('rationale')}  {dim(rec.get('rationale', '(none)'))}")
    print(f"  {bold('status')}     {status_line(rec)}")


def flip_if_complete(path, rec):
    """Persist approvals; flip to .approved.json only when the count is met."""
    if len(rec.get("approvers", [])) >= needed(rec):
        rec["approved_ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        out = path.with_name(f"{rec['id']}.approved.json")
        json.dump(rec, open(out, "w"), indent=2)
        path.unlink()
        print(f"  {c(OK, '→ APPROVED')}  {dim(out.name)}")
        return True
    json.dump(rec, open(path, "w"), indent=2)
    print(f"  {c(WAIT, '→ still pending')}  {status_line(rec)}")
    return False


def add_approval(path, rec, default_id):
    """Add ONE approver entry. Same-id repeat requires explicit confirmation."""
    approvers = rec.setdefault("approvers", [])
    a = input(f"  approver id [{default_id}]: ").strip() or default_id
    if a in approvers:
        print(f"  {c(WAIT, '!')} '{a}' already approved this gate. A second entry by the "
              f"same person is the solo-operator ritual (DECISIONS.md).")
        if input("  confirm second entry as the same approver [y/N]? ").strip().lower() != "y":
            print(dim("  no entry added"))
            return False
    approvers.append(a)
    rec.setdefault("approval_log", []).append(
        {"approver": a, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
    flip_if_complete(path, rec)
    return True


def deny(path, rec):
    rec["reason"] = input("  reason: ").strip() or "denied"
    rec["denied_ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    out = path.with_name(f"{rec['id']}.denied.json")
    json.dump(rec, open(out, "w"), indent=2)
    path.unlink()
    print(f"  {c(DENY, '→ DENIED')}  {dim(out.name)}")


def review_each(pending, default_id):
    total = len(pending)
    for i, path in enumerate(pending, 1):
        rec = load(path)
        show(rec, i, total)
        ans = input(f"  {bold('approve / deny / skip [a/d/s]?')} ").strip().lower()
        if ans == "a":
            add_approval(path, rec, default_id)
        elif ans == "d":
            deny(path, rec)
        else:
            print(dim("  → skipped (untouched)"))
    print()
    summarize(default_id)


def summarize(default_id):
    left = sorted(GATES.glob("*.pending.json"))
    if not left:
        print(c(OK, "All gates resolved.") + " Re-run the blocked tool calls; approved ones execute.")
        return
    print(f"{bold(str(len(left)))} gate(s) still pending:")
    for path in left:
        rec = load(path)
        print(f"  {badge(rec)} {rec['id']}  {status_line(rec)}")
    if any(len(load(p).get("approvers", [])) > 0 for p in left):
        print(dim(f"run gate_review.py again to add the awaited entries "
                  f"(same approver must confirm the solo ritual)"))


def main():
    # HITL integrity: approval must come from a human at a keyboard. Refuse
    # piped/redirected stdin so agents cannot `echo y | gate_review.py`
    # (incident 2026-07-12, DECISIONS.md).
    if not sys.stdin.isatty():
        print("gate_review.py: stdin is not a terminal. Approvals must be "
              "entered interactively by a human; refusing piped input.", file=sys.stderr)
        sys.exit(3)
    batch = "--batch" in sys.argv
    pending = sorted(GATES.glob("*.pending.json"))
    if not pending:
        print("No pending gates.")
        return
    default_id = os.environ.get("USER", "human")

    if batch:
        print(f"\n{bold(str(len(pending)) + ' pending gate(s)')}\n")
        for i, path in enumerate(pending, 1):
            rec = load(path)
            print(f"{i:2}. {badge(rec)} {rec.get('statement', '(none)')}")
            print(f"      {status_line(rec)}")
        print()
        ans = input(f"{bold('[a]')} add one approval to ALL as '{default_id}'   "
                    f"{bold('[r]')} review one-by-one   {bold('[q]')} quit\n"
                    f"choice [a/r/q]? ").strip().lower()
        if ans == "a":
            for path in pending:
                rec = load(path)
                approvers = rec.setdefault("approvers", [])
                if default_id in approvers:
                    show(rec)
                    add_approval(path, rec, default_id)  # asks the ritual confirm
                else:
                    approvers.append(default_id)
                    rec.setdefault("approval_log", []).append(
                        {"approver": default_id,
                         "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
                    print(f"{badge(rec)} {rec['id']}")
                    flip_if_complete(path, rec)
            print()
            summarize(default_id)
            return
        if ans != "r":
            print("Nothing changed.")
            return
        review_each(pending, default_id)
        return

    review_each(pending, default_id)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\naborted; remaining gates untouched")
        sys.exit(1)
