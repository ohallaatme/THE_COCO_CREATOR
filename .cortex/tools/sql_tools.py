"""Snowflake SQL tools per .cortex/tools/REGISTRY.md standards.

Two registered tools share this implementation (standard #5: one
parameterized implementation, distinct privilege-stating names):

  run_sql_readonly  (G0)  single read-only statement
  run_sql_write     (G2)  single write statement; requires an idempotency
                          key and a human approval file per docs/HITL.md

Gate enforcement note: the runtime's PreToolUse hook sees only the harness
tool name ("Bash"), so run_sql_write enforces the approval-file protocol
itself, using the same digest format as hooks/scripts/pre_tool_gate.py.
Approvals are call-specific: digest({"tool": ..., "args": ...}).

Connection: ./connections.toml at the repo root (0600, gitignored), selected
via SNOWFLAKE_HOME unless the caller already set it.
"""
import argparse, hashlib, json, os, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATE = ROOT / ".cortex" / "state"
GATES = STATE / "gates"
TOOL_LOG = STATE / "tool-log"
IDEMPOTENCY_LEDGER = TOOL_LOG / "idempotency.jsonl"

OUTPUT_CAP_CHARS = 8000        # ~2k tokens (standard #4)
DEFAULT_TIMEOUT_S = 60         # standard #3
DEFAULT_MAX_ROWS = 200

READONLY_KEYWORDS = {"SELECT", "SHOW", "DESCRIBE", "DESC", "EXPLAIN", "LIST", "WITH"}
# SQL that maps to the policy's "never" list regardless of gate approval.
NEVER_SQL = re.compile(r"^\s*DROP\s+(DATABASE|ACCOUNT)\b", re.IGNORECASE)
# RBAC statements are G3 (dual approval) per gates.policy.json grant_role/
# revoke_role — classified at statement level (DECISIONS.md 2026-07-11).
G3_SQL = re.compile(r"^\s*(GRANT|REVOKE)\b|^\s*(CREATE|DROP|ALTER)\s+ROLE\b", re.IGNORECASE)


def digest(obj) -> str:
    """Identical to hooks/scripts/_common.digest — approvals must match."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode()).hexdigest()[:16]


def trace(name: str, record: dict):
    path = STATE / "traces" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **record}
    with open(path, "a") as f:
        f.write(json.dumps(record) + "\n")


def fail(msg: str, code: int = 2):
    print(msg, file=sys.stderr)
    sys.exit(code)


def first_keyword(sql: str) -> str:
    body = re.sub(r"^\s*(--[^\n]*\n|/\*.*?\*/\s*)*", "", sql, flags=re.DOTALL)
    m = re.match(r"\s*([A-Za-z]+)", body)
    return m.group(1).upper() if m else ""


def validate_single_statement(sql: str):
    if re.search(r";\s*\S", sql):
        fail("[sql_tools] one statement per call: found content after ';'. "
             "Split into separate calls (each write gets its own gate).")


def check_write_gate(tool: str, args: dict, rationale: str, level: str = "G2") -> str:
    """Approval-file protocol from docs/HITL.md, mirroring pre_tool_gate.py.
    G3 requires two approver entries (docs/HITL.md dual approval)."""
    need = 2 if level == "G3" else 1
    d = digest({"tool": tool, "args": args})
    trace("gates.jsonl", {"agent": os.environ.get("AGENT_NAME", "unknown"),
                          "tool": tool, "digest": d, "level": level})
    GATES.mkdir(parents=True, exist_ok=True)
    denied = GATES / f"{d}.denied.json"
    approved = GATES / f"{d}.approved.json"
    if denied.exists():
        fail(f"[gate {level}] call {d} was DENIED by a human. Do not retry; re-plan.")
    if approved.exists():
        rec = json.load(open(approved))
        approvers = [a for a in rec.get("approvers", [rec.get("approver")]) if a]
        if len(approvers) >= need:
            return d
        fail(f"[gate {level}] {approved.name} has {len(approvers)}/{need} approver entries. Waiting.")
    pending = GATES / f"{d}.pending.json"
    if not pending.exists():
        json.dump({"id": d, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                   "agent": os.environ.get("AGENT_NAME", "unknown"), "tool": tool,
                   "args_digest": d, "level": level, "rationale": rationale,
                   "statement": args.get("statement", "")},
                  open(pending, "w"), indent=2)
    fail(f"[gate {level}] call {d} requires human approval ({need} approver entr{'ies' if need > 1 else 'y'}).\n"
         f"Wrote {pending}.\n"
         f"A human must rename it to {d}.approved.json adding "
         f'{{"approvers": [...]}} (or to {d}.denied.json with a reason). '
         f"Then re-run the identical command. Tip: .venv/bin/python .cortex/tools/gate_review.py")


def idempotency_lookup(key: str):
    if not IDEMPOTENCY_LEDGER.exists():
        return None
    for line in open(IDEMPOTENCY_LEDGER):
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("key") == key and rec.get("status") == "success":
            return rec
    return None


def idempotency_record(key: str, d: str, log_pointer: str):
    TOOL_LOG.mkdir(parents=True, exist_ok=True)
    with open(IDEMPOTENCY_LEDGER, "a") as f:
        f.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "key": key, "digest": d, "status": "success",
                            "log": log_pointer}) + "\n")


def execute(sql: str, connection: str, timeout: int, max_rows: int) -> dict:
    os.environ.setdefault("SNOWFLAKE_HOME", str(ROOT))
    import snowflake.connector
    conn = snowflake.connector.connect(connection_name=connection,
                                       login_timeout=300,
                                       external_browser_timeout=240,
                                       network_timeout=timeout)
    try:
        cur = conn.cursor()
        cur.execute(sql, timeout=timeout)
        columns = [c[0] for c in cur.description] if cur.description else []
        rows = cur.fetchmany(max_rows + 1) if columns else []
        truncated = len(rows) > max_rows
        return {"sfqid": cur.sfqid, "columns": columns,
                "rows": [list(r) for r in rows[:max_rows]],
                "rowcount": cur.rowcount, "row_truncated": truncated}
    finally:
        conn.close()


def emit(result: dict, tool: str, d: str) -> str:
    """Standard #4: cap stdout, write full result to tool-log, return pointer."""
    TOOL_LOG.mkdir(parents=True, exist_ok=True)
    log_path = TOOL_LOG / f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{tool}-{d}.json"
    with open(log_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    pointer = str(log_path.relative_to(ROOT))
    out = json.dumps({**result, "full_output": pointer}, default=str)
    if len(out) > OUTPUT_CAP_CHARS:
        slim = {"sfqid": result.get("sfqid"), "columns": result.get("columns"),
                "rowcount": result.get("rowcount"), "rows_omitted": True,
                "truncated_to_pointer": True, "full_output": pointer}
        out = json.dumps(slim, default=str)
    return out


def main(mode: str):
    p = argparse.ArgumentParser(prog=f"run_sql_{mode}")
    p.add_argument("statement", help="a single SQL statement")
    # Least-privilege by default: RO role for reads, RW for writes.
    # "default" (ACCOUNTADMIN) must be requested explicitly, e.g. for RBAC DDL.
    p.add_argument("--connection", default=("master_ro" if mode == "readonly" else "master_rw"),
                   help="connections.toml section")
    p.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_S)
    p.add_argument("--max-rows", type=int, default=DEFAULT_MAX_ROWS)
    if mode == "write":
        p.add_argument("--key", required=True, help="idempotency key (standard #2)")
        p.add_argument("--rationale", default="", help="why this write; shown to approver")
    a = p.parse_args()
    tool = f"run_sql_{mode}"
    sql = a.statement.strip()
    validate_single_statement(sql)
    kw = first_keyword(sql)

    if NEVER_SQL.match(sql):
        trace("gates.jsonl", {"tool": tool, "level": "NEVER", "keyword": kw})
        fail(f"[gate] '{kw} DATABASE/ACCOUNT' is on the never list (gates.policy.json). Denied.")

    if mode == "readonly":
        if kw not in READONLY_KEYWORDS:
            fail(f"[run_sql_readonly] statement begins with '{kw}', not a read-only "
                 f"keyword {sorted(READONLY_KEYWORDS)}. Use run_sql_write (G2 gate).")
        d = digest({"tool": tool, "args": {"statement": sql, "connection": a.connection}})
    else:
        prior = idempotency_lookup(a.key)
        if prior:
            print(json.dumps({"idempotent_skip": True, "key": a.key,
                              "prior_log": prior.get("log")}))
            return
        gate_args = {"statement": sql, "connection": a.connection, "idempotency_key": a.key}
        level = "G3" if G3_SQL.match(sql) else "G2"
        d = check_write_gate(tool, gate_args, a.rationale, level)  # exits unless approved

    t0 = time.time()
    try:
        result = execute(sql, a.connection, a.timeout, a.max_rows)
    except Exception as e:
        trace("tools.jsonl", {"tool": tool, "digest": d, "keyword": kw,
                              "status": "error", "error": str(e)[:300]})
        fail(f"[{tool}] error: {e}", code=1)
    result["elapsed_s"] = round(time.time() - t0, 2)
    out = emit(result, tool, d)
    trace("tools.jsonl", {"tool": tool, "digest": d, "keyword": kw,
                          "status": "success", "rowcount": result.get("rowcount"),
                          "elapsed_s": result["elapsed_s"], "sfqid": result.get("sfqid")})
    if mode == "write":
        idempotency_record(a.key, d, json.loads(out)["full_output"])
    print(out)
