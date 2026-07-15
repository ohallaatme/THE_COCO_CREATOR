"""coco_dispatch — drive a Cortex Code (coco) agent session over ACP.

Usage:
  .venv/bin/python .cortex/tools/coco_dispatch.py            # process coco mailbox
  .venv/bin/python .cortex/tools/coco_dispatch.py "<prompt>" # custom task

Spawns `cortex acp serve` (stdio JSON-RPC), creates a session rooted at the
repo, sends the prompt, auto-grants coco's session tool permissions, and
streams progress. HITL boundary: this dispatches WORK to coco; framework
gate approvals (gate_review.py) remain human-only and are never sent here.
Use absolute paths in prompts/envelopes — the peer's cwd is not guaranteed.
"""
import json, os, subprocess, sys, threading, time, queue
from pathlib import Path

REPO = str(Path(__file__).resolve().parents[2])
DEFAULT_PROMPT = (
    "You are agent coco in this repo A2A protocol. Read AGENTS.md and "
    "docs/A2A-PROTOCOL.md, then process your mailbox at "
    f"{REPO}/.cortex/state/messages/coco/inbox/ - write an ack envelope to "
    f"{REPO}/.cortex/state/messages/coder/inbox/ first, then execute the task "
    "with READ-ONLY SQL only (no writes, no DDL; use connection master_ro "
    "if a choice exists) and deliver your result envelope to "
    f"{REPO}/.cortex/state/messages/coder/inbox/ conforming to the contract "
    "named in the task.")
PROMPT = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PROMPT

env = dict(os.environ, SNOWFLAKE_HOME=REPO)
proc = subprocess.Popen(["cortex", "acp", "serve"], stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                        cwd=REPO, text=True, bufsize=1, env=env)
outq = queue.Queue()
threading.Thread(target=lambda: [outq.put(l) for l in proc.stdout], daemon=True).start()

nid = 0
pending = {}
def request(method, params):
    global nid
    nid += 1
    pending[nid] = method
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": nid, "method": method, "params": params}) + "\n")
    proc.stdin.flush()
    return nid

def respond(rid, result):
    proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}) + "\n")
    proc.stdin.flush()

request("initialize", {"protocolVersion": 1, "clientCapabilities": {"fs": {"readTextFile": False, "writeTextFile": False}}})

session_id = None
prompt_req = None
deadline = time.time() + 480
text_buf = []

while time.time() < deadline:
    try:
        line = outq.get(timeout=deadline - time.time())
    except queue.Empty:
        break
    line = line.strip()
    if not line:
        continue
    try:
        msg = json.loads(line)
    except json.JSONDecodeError:
        continue

    if "id" in msg and "result" in msg:          # response to our request
        m = pending.pop(msg["id"], "")
        if m == "initialize":
            request("session/new", {"cwd": REPO, "mcpServers": []})
        elif m == "session/new":
            session_id = msg["result"]["sessionId"]
            print(f"[client] session {session_id}")
            prompt_req = request("session/prompt", {"sessionId": session_id,
                                 "prompt": [{"type": "text", "text": PROMPT}]})
        elif m == "session/prompt":
            print(f"[client] turn ended: {msg['result'].get('stopReason')}")
            break
    elif "id" in msg and "error" in msg:
        print(f"[client] ERROR on {pending.pop(msg['id'], '?')}: {msg['error']}")
        break
    elif msg.get("method") == "session/request_permission":
        opts = msg["params"]["options"]
        tc = msg["params"].get("toolCall", {})
        pick = next((o for o in opts if o.get("kind") in ("allow_once", "allow_always")), opts[0])
        print(f"[perm] {tc.get('title', tc.get('kind', '?'))} -> {pick.get('name')}")
        respond(msg["id"], {"outcome": {"outcome": "selected", "optionId": pick["optionId"]}})
    elif msg.get("method") == "session/update":
        u = msg["params"].get("update", {})
        k = u.get("sessionUpdate")
        if k == "agent_message_chunk":
            c = u.get("content", {})
            if c.get("type") == "text":
                text_buf.append(c["text"])
        elif k == "tool_call":
            print(f"[tool] {u.get('title', u.get('kind'))} ({u.get('status')})")
        elif k == "tool_call_update" and u.get("status") in ("completed", "failed"):
            print(f"[tool] -> {u.get('status')}")
    elif "id" in msg:                             # unknown request from agent
        respond(msg["id"], {})

print("=" * 60)
print("COCO FINAL MESSAGE:")
print("".join(text_buf)[-2500:])
proc.terminate()
