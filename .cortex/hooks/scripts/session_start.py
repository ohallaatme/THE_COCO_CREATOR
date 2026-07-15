#!/usr/bin/env python3
"""Session bootstrap: surface plan, pending gates, unread mailboxes, and persona."""
import glob, os

def main():
    pend = glob.glob(os.path.join(".cortex", "state", "gates", "*.pending.json"))
    if pend:
        print(f"[gates] {len(pend)} pending approval(s): " + ", ".join(os.path.basename(p) for p in pend))
    for inbox in glob.glob(os.path.join(".cortex", "state", "messages", "*", "inbox", "*.json")):
        print(f"[mail] unread: {inbox}")
    plan = os.path.join(".cortex", "state", "PLAN.md")
    if os.path.exists(plan):
        print("[plan] .cortex/state/PLAN.md exists - read it before acting.")
    persona = os.path.join("persona", "PERSONA.md")
    if os.path.exists(persona):
        with open(persona, encoding="utf-8") as f:
            body = f.read()
        h1 = ""
        for line in body.splitlines():
            if line.startswith("# "):
                h1 = line[2:].strip()
                break
        print(f"[persona] persona/PERSONA.md — {h1} loaded")
        if "THEME_SONG:PENDING_SEARCH" in body:
            print("[persona] theme song pending: search and propose candidates "
                  "this session (see persona/PERSONA.md '## Theme Song')")

if __name__ == "__main__":
    main()
