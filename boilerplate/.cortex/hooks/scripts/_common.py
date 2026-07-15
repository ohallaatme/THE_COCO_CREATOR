"""Shared helpers for hook scripts. Hooks receive a JSON event on stdin."""
import hashlib, json, os, sys, time

STATE = os.path.join(".cortex", "state")

def read_event():
    try:
        return json.load(sys.stdin)
    except Exception:
        return {}

def digest(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]

def trace(name: str, record: dict):
    path = os.path.join(STATE, "traces", name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **record}
    with open(path, "a") as f:
        f.write(json.dumps(record) + "\n")

def block(msg: str):
    print(msg, file=sys.stderr)
    sys.exit(2)
