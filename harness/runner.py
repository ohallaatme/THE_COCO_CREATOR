#!/usr/bin/env python3
"""Headless agent runner (BUILD_PLAN 1.1).

Loads an AGENT.md (YAML front matter + markdown body), allocates tier
budgets via context_manager.budget, injects long-term memory via
context_manager.memory, assembles the agent's system content (body +
summary contract + memory), and runs the loop headlessly by subprocessing
your local agent CLI (set AGENT_CLI; default `claude`):

    <agent-cli> -p "<task>" --append-system-prompt "<system>" \
                --allowedTools <mapped from tools.allow> \
                --max-turns N --output-format json

The executor is deliberately a plain function `execute(system, prompt,
tools, max_turns) -> dict` so an executor for any other runtime or SDK can
be swapped in via run(..., executor=...) without touching anything else.

After the run, the final message is checked against the section headers of
the contract named in front matter (summary_contract); missing headers
attach a structured warning to the result. Every real run appends a record
to .cortex/state/traces/runs.jsonl.

CLI:
    python3 harness/runner.py <AGENT.md path> "<task>" [--max-turns 6] [--dry-run]

--dry-run prints the assembled system content + budget allocation and makes
no model call (works offline, no dependencies beyond the stdlib).

Front matter is parsed with pyyaml when importable, else with a bundled
minimal parser sufficient for this repo's AGENT.md files (nested maps,
inline lists/dicts, folded scalars, comments).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from context_manager.budget import Tier, allocate          # noqa: E402
from context_manager.memory import MemoryStore              # noqa: E402

FM_RE = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.S)

# GUIDE 5.1: the system tier (AGENT.md itself) must never truncate; memory
# gets a small guaranteed floor. All other tiers are purely weight-driven.
TIER_FLOORS = {"system": 3000, "memory": 1000}
DEFAULT_WINDOW = 200_000
DEFAULT_WEIGHTS = {"system": 0.08, "memory": 0.07, "retrieval": 0.35, "history": 0.50}

# Framework tool names (tools.allow) -> agent-CLI tool names.
# Unknown names pass through unchanged (harmless: the CLI ignores names it
# does not recognize, and custom tools may match a future registration).
TOOL_MAP = {
    "read_file": "Read",
    "grep": "Grep",
    "list_dir": "Glob",
    "write_file": "Write",
    "edit_file": "Edit",
    "run_shell": "Bash",
}

CLI_TIMEOUT_S = 900


# ---------------------------------------------------------------- parsing
def _split_top(s: str) -> list[str]:
    """Split on commas outside brackets/braces (flat structures only)."""
    parts, depth, cur = [], 0, []
    for ch in s:
        if ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if "".join(cur).strip():
        parts.append("".join(cur))
    return parts


def _coerce(v: str):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_coerce(x) for x in _split_top(inner)] if inner else []
    if v.startswith("{") and v.endswith("}"):
        out = {}
        for part in _split_top(v[1:-1]):
            k, _, val = part.partition(":")
            out[k.strip()] = _coerce(val)
        return out
    if v in ("true", "True"):
        return True
    if v in ("false", "False"):
        return False
    try:
        return int(v)
    except ValueError:
        pass
    try:
        return float(v)
    except ValueError:
        pass
    return v.strip("'\"")


def _parse_front_matter_minimal(text: str) -> dict:
    """Bundled fallback YAML-subset parser so the runner works on bare
    python3. Supports: scalars, nested maps by indentation, inline lists
    [a, b], inline dicts {k: v}, folded (>) and literal (|) block scalars,
    and trailing comments."""
    root: dict = {}
    stack: list[tuple[int, dict]] = [(-1, root)]
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        i += 1
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip())
        line = re.sub(r"\s+#.*$", "", raw.strip())
        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        parent = stack[-1][1]
        key, _, val = line.partition(":")
        key, val = key.strip(), val.strip()
        if val == "":
            child: dict = {}
            parent[key] = child
            stack.append((indent, child))
        elif val in (">", "|"):
            block = []
            while i < len(lines) and (
                not lines[i].strip()
                or len(lines[i]) - len(lines[i].lstrip()) > indent
            ):
                block.append(lines[i].strip())
                i += 1
            joiner = " " if val == ">" else "\n"
            parent[key] = joiner.join(b for b in block if b)
        else:
            parent[key] = _coerce(val)
    return root


def parse_agent_md(path: str | Path) -> tuple[dict, str]:
    """Return (front_matter_dict, markdown_body) for an AGENT.md file."""
    text = Path(path).read_text()
    m = FM_RE.match(text)
    if not m:
        raise ValueError(f"{path}: no YAML front matter (expected leading --- block)")
    fm_text, body = m.group(1), m.group(2)
    try:
        import yaml  # type: ignore
        front = yaml.safe_load(fm_text)
    except ImportError:
        front = _parse_front_matter_minimal(fm_text)
    if not isinstance(front, dict):
        raise ValueError(f"{path}: front matter did not parse to a mapping")
    return front, body.strip()


# ---------------------------------------------------------------- budgets
def allocate_budget(front: dict, window: int = DEFAULT_WINDOW) -> tuple[dict, float]:
    """Tier budgets from front matter via context_manager.budget.allocate.
    Respects context.window_target (tau) and the four tier weights."""
    ctx = front.get("context", {}) or {}
    tau = float(ctx.get("window_target", 0.60))
    weights = ctx.get("budget", DEFAULT_WEIGHTS) or DEFAULT_WEIGHTS
    tiers = [Tier(name=k, weight=float(w), floor=TIER_FLOORS.get(k, 0))
             for k, w in weights.items()]
    return allocate(window, tau, tiers), tau


# ---------------------------------------------------------------- memory
def inject_memory(task: str, budget_tokens: int, root: Path = ROOT) -> list:
    """Fill the memory tier from .cortex/state/memory via MemoryStore.inject
    (scores notes against the task brief, selects under budget, bumps usage
    counters on the winners)."""
    mem_root = root / ".cortex" / "state" / "memory"
    mem_root.mkdir(parents=True, exist_ok=True)
    store = MemoryStore(root=str(mem_root))
    return store.inject(task, budget_tokens)


# ---------------------------------------------------------------- assembly
def load_contract(front: dict, root: Path = ROOT) -> tuple[str, str]:
    """Return (contract_path, contract_text); empty strings when absent."""
    rel = front.get("summary_contract", "")
    if not rel:
        return "", ""
    p = Path(rel)
    if not p.is_absolute():
        p = root / rel
    return str(p), (p.read_text() if p.exists() else "")


def contract_headers(contract_text: str) -> list[str]:
    """The '## ...' section headers a conformant summary must contain."""
    return [ln.strip() for ln in contract_text.splitlines() if ln.startswith("## ")]


def check_contract(final_message: str, headers: list[str]) -> list[str]:
    """Return the headers missing from the final message. Matching is on the
    header core (text before any parenthetical), case-insensitive, so agents
    that abbreviate '## Map (entity -> one-line purpose)' to '## Map' pass."""
    low = final_message.lower()
    missing = []
    for h in headers:
        core = h.split("(")[0].strip().lower()
        if core not in low:
            missing.append(h)
    return missing


def assemble_system(front: dict, body: str, contract_text: str,
                    memory_notes: list) -> str:
    parts = [body]
    if contract_text:
        parts.append(
            "## Summary contract\n"
            "Your final message MUST contain every section header below:\n\n"
            + contract_text.strip()
        )
    if memory_notes:
        lines = "\n".join(f"- [{n.id}] {n.text.strip()}" for n in memory_notes)
        parts.append("## Long-term memory (injected, treat as prior knowledge)\n" + lines)
    return "\n\n".join(parts)


def map_tools(front: dict) -> list[str]:
    allow = (front.get("tools", {}) or {}).get("allow", []) or []
    return [TOOL_MAP.get(t, t) for t in allow]


# ---------------------------------------------------------------- executor
def execute(system: str, prompt: str, tools: list[str], max_turns: int) -> dict:
    """Default executor: subprocess the local agent CLI headlessly. The
    binary comes from the AGENT_CLI env var (default `claude`; any
    CLI accepting the same flags works). Returns {"text": <final message>,
    "raw": <parsed CLI json>}. Swappable: pass any callable with this
    signature to run(..., executor=...) — e.g. an SDK-based executor."""
    agent_cli = os.environ.get("AGENT_CLI", "claude")
    cmd = [
        agent_cli, "-p", prompt,
        "--append-system-prompt", system,
        "--max-turns", str(max_turns),
        "--output-format", "json",
    ]
    if tools:
        cmd += ["--allowedTools", ",".join(tools)]
    proc = subprocess.run(cmd, capture_output=True, text=True,
                          timeout=CLI_TIMEOUT_S, cwd=str(ROOT))
    stdout = proc.stdout.strip()
    if proc.returncode != 0 and not stdout:
        raise RuntimeError(f"agent CLI '{agent_cli}' failed (exit {proc.returncode}): "
                           f"{proc.stderr.strip()[:500]}")
    try:
        raw = json.loads(stdout)
    except json.JSONDecodeError:
        raw = {"result": stdout, "unparsed": True}
    return {"text": raw.get("result", "") or "", "raw": raw}


# ---------------------------------------------------------------- tracing
def write_run_record(record: dict, root: Path = ROOT) -> Path:
    traces = root / ".cortex" / "state" / "traces"
    traces.mkdir(parents=True, exist_ok=True)
    path = traces / "runs.jsonl"
    with open(path, "a") as f:
        f.write(json.dumps(record, default=str) + "\n")
    return path


# ---------------------------------------------------------------- run
def run(agent_md: str, task: str, max_turns: int = 6, dry_run: bool = False,
        window: int = DEFAULT_WINDOW, executor=execute, root: Path = ROOT) -> dict:
    front, body = parse_agent_md(agent_md)
    name = front.get("name", Path(agent_md).parent.name)
    version = str(front.get("version", "0"))
    budgets, tau = allocate_budget(front, window)
    contract_path, contract_text = load_contract(front, root)
    memory_notes = inject_memory(task, budgets.get("memory", 0), root)
    system = assemble_system(front, body, contract_text, memory_notes)
    tools = map_tools(front)

    out = {
        "agent": name, "version": version, "tau": tau, "window": window,
        "budgets": budgets, "tools": tools, "system": system,
        "contract": contract_path,
        "contract_headers": contract_headers(contract_text),
        "memory_notes": [n.id for n in memory_notes],
    }
    if dry_run:
        return out

    t0 = time.time()
    result = executor(system, task, tools, max_turns)
    duration_s = round(time.time() - t0, 2)
    missing = check_contract(result["text"], out["contract_headers"])
    warnings = []
    if missing:
        warnings.append({
            "type": "contract_violation",
            "contract": contract_path,
            "missing_headers": missing,
        })
    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "agent": name, "version": version,
        "task_digest": hashlib.sha256(task.encode()).hexdigest()[:16],
        "budget": budgets, "duration_s": duration_s,
        "contract_ok": not missing,
        "num_turns": result["raw"].get("num_turns"),
        "is_error": bool(result["raw"].get("is_error")),
    }
    write_run_record(record, root)
    out.update(text=result["text"], raw=result["raw"], warnings=warnings,
               contract_ok=not missing, duration_s=duration_s, record=record)
    return out


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="harness/runner.py",
        description="Headless agent runner: AGENT.md -> budgets -> memory -> agent CLI")
    ap.add_argument("agent_md", help="path to an AGENT.md")
    ap.add_argument("task", help="the task brief")
    ap.add_argument("--max-turns", type=int, default=6)
    ap.add_argument("--dry-run", action="store_true",
                    help="print assembled system content + budget allocation; no model call")
    ap.add_argument("--window", type=int, default=DEFAULT_WINDOW,
                    help=f"context window size in tokens (default {DEFAULT_WINDOW})")
    a = ap.parse_args(argv)

    r = run(a.agent_md, a.task, max_turns=a.max_turns, dry_run=a.dry_run,
            window=a.window)

    print(f"=== agent: {r['agent']} v{r['version']} ===")
    print(f"window={r['window']} tau={r['tau']}")
    print("Budget allocation (tokens): "
          + " ".join(f"{k}={v}" for k, v in r["budgets"].items()))
    print(f"Allowed tools: {', '.join(r['tools']) or '(none)'}")
    print(f"Contract: {r['contract'] or '(none)'}")
    print(f"Memory notes injected: {len(r['memory_notes'])}")
    if a.dry_run:
        print("--- assembled system content (dry run; no model call) ---")
        print(r["system"])
        return 0

    print(f"--- final message (duration {r['duration_s']}s, "
          f"contract_ok={r['contract_ok']}) ---")
    print(r["text"])
    for w in r["warnings"]:
        print(f"WARNING {w['type']}: missing headers {w['missing_headers']}",
              file=sys.stderr)
    return 1 if r["raw"].get("is_error") else 0


if __name__ == "__main__":
    sys.exit(main())
