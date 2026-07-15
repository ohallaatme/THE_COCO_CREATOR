#!/usr/bin/env python3
"""HITL gate enforcement (docs/HITL.md). Blocks G2/G3 calls until an
approval file with a matching args digest exists."""
import json, os, sys, time
from _common import read_event, digest, trace, block, STATE

POLICY = json.load(open(os.path.join(".cortex", "hooks", "gates.policy.json")))
GATES = os.path.join(STATE, "gates")

def gate_for(tool: str) -> str:
    if tool in POLICY.get("never", []):
        return "NEVER"
    for level in ("G3", "G2", "G1"):
        if tool in POLICY.get(level, []):
            return level
    return POLICY.get("default", "G0")

def main():
    ev = read_event()
    tool = ev.get("tool_name", ev.get("tool", "unknown"))
    args = ev.get("tool_input", ev.get("args", {}))
    agent = ev.get("agent", os.environ.get("AGENT_NAME", "unknown"))
    d = digest({"tool": tool, "args": args})
    level = gate_for(tool)
    trace("gates.jsonl", {"agent": agent, "tool": tool, "digest": d, "level": level})

    if level == "NEVER":
        block(f"[gate] {tool} is on the never list. Denied.")
    if level in ("G0", "G1"):
        return  # G1 surfacing happens via the trace + run summary
    # G2 / G3: look for an approval matching this exact call
    os.makedirs(GATES, exist_ok=True)
    approved = os.path.join(GATES, f"{d}.approved.json")
    denied = os.path.join(GATES, f"{d}.denied.json")
    if os.path.exists(denied):
        block(f"[gate {level}] call {d} was DENIED by a human. Do not retry; re-plan.")
    if os.path.exists(approved):
        rec = json.load(open(approved))
        approvers = rec.get("approvers", [rec.get("approver")])
        need = 2 if level == "G3" else 1
        if len([a for a in approvers if a]) >= need:
            return  # approved
        block(f"[gate G3] call {d} has {len(approvers)}/2 approvals. Waiting.")
    pending = os.path.join(GATES, f"{d}.pending.json")
    if not os.path.exists(pending):
        json.dump({"id": d, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "agent": agent, "tool": tool, "args_digest": d,
                   "level": level, "rationale": ev.get("rationale", "")},
                  open(pending, "w"), indent=2)
    block(f"[gate {level}] call {d} requires human approval. "
          f"Wrote {pending}. A human must rename it to {d}.approved.json "
          f"with an 'approvers' list. Pause this action and continue other work, "
          f"or wait.")

if __name__ == "__main__":
    main()
