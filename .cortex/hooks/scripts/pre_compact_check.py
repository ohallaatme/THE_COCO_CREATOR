#!/usr/bin/env python3
"""Enforce semantic-boundary compaction: warn if compaction fires while the
last trace suggests mid-derivation work (a failed tool call or open edit)."""
import json, os
from _common import trace

def main():
    tools = os.path.join(".cortex", "state", "traces", "tools.jsonl")
    last = None
    if os.path.exists(tools):
        lines = open(tools).read().strip().splitlines()
        if lines:
            last = json.loads(lines[-1])
    boundary_ok = not (last and last.get("ok") is False)
    trace("run.jsonl", {"event": "compaction", "boundary_ok": boundary_ok})
    if not boundary_ok:
        # Warn (exit 0) rather than block: the numeric condition may be urgent.
        print("[compaction] Last tool call failed - you may be mid-derivation. "
              "Prefer finishing or checkpointing the subtask, then compact.")

if __name__ == "__main__":
    main()
