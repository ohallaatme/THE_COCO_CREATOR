"""A2A envelope helpers (docs/A2A-PROTOCOL.md): build, validate, and move
JSON envelopes through the file mailboxes at .cortex/state/messages/.
Stdlib only; the schema of record is contracts/envelope.schema.json."""
import json, os, uuid
from datetime import datetime, timezone

TYPES = {"task", "result", "event", "error", "ack"}
REQUIRED = ("id", "ts", "from", "to", "type", "payload")

def make_envelope(from_agent, to_agent, type, payload, contract=None,
                  correlation_id=None, priority=1, token_budget=None) -> dict:
    """Build a validated envelope with a unique id and UTC ISO timestamp."""
    env = {
        "id": f"{type}-{uuid.uuid4().hex}",
        "ts": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "from": from_agent,
        "to": to_agent,
        "type": type,
        "correlation_id": correlation_id,
        "priority": priority,
        "contract": contract,
        "token_budget": token_budget,
        "payload": payload,
    }
    validate(env)
    return env

def validate(envelope: dict) -> dict:
    """Check an envelope against contracts/envelope.schema.json rules;
    raise ValueError with the first violation, return the envelope."""
    missing = [k for k in REQUIRED if envelope.get(k) in (None, "")]
    if missing:
        raise ValueError(f"envelope missing required field(s): {', '.join(missing)}")
    if envelope["type"] not in TYPES:
        raise ValueError(f"envelope type {envelope['type']!r} not in {sorted(TYPES)}")
    if envelope["type"] == "task" and not envelope.get("contract"):
        raise ValueError("task envelopes must name the contract the result conforms to")
    priority = envelope.get("priority", 1)
    if not isinstance(priority, int) or not 0 <= priority <= 2:
        raise ValueError(f"priority must be an integer in 0-2, got {priority!r}")
    if not isinstance(envelope["payload"], dict):
        raise ValueError("payload must be an object (pointers, not bulk content)")
    return envelope

def _inbox(agent: str, root: str) -> str:
    return os.path.join(root, ".cortex", "state", "messages", agent, "inbox")

def send(envelope: dict, root=".") -> str:
    """Write a validated envelope to the recipient's inbox; return the path."""
    validate(envelope)
    inbox = _inbox(envelope["to"], root)
    os.makedirs(inbox, exist_ok=True)
    path = os.path.join(inbox, f"{envelope['id']}.json")
    with open(path, "w") as f:
        json.dump(envelope, f, indent=2)
        f.write("\n")
    return path

def ack(task_envelope: dict, from_agent: str, root=".") -> str:
    """Acknowledge a received envelope: write an ack (correlation_id = its id)
    back to the sender's inbox; return the written path."""
    env = make_envelope(
        from_agent, task_envelope["from"], "ack",
        {"acknowledged": task_envelope["id"]},
        correlation_id=task_envelope["id"])
    return send(env, root)

def read_inbox(agent: str, root=".", seen=None) -> list[dict]:
    """Read an agent's inbox, deduped on envelope id (delivery is
    at-least-once). Pass a persistent `seen` set to dedupe across calls;
    it is updated in place."""
    seen = set() if seen is None else seen
    inbox = _inbox(agent, root)
    if not os.path.isdir(inbox):
        return []
    out = []
    for fn in sorted(os.listdir(inbox)):
        if not fn.endswith(".json"):
            continue
        with open(os.path.join(inbox, fn)) as f:
            env = json.load(f)
        if env.get("id") in seen:
            continue
        seen.add(env.get("id"))
        out.append(env)
    return out
