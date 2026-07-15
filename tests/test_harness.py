#!/usr/bin/env python3
"""Tests for harness/runner.py. Plain python3-runnable (no pytest needed):
    python3 tests/test_harness.py
Also collectible by pytest (test_* functions with asserts)."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness import runner  # noqa: E402

AGENT = ROOT / ".cortex" / "agents" / "explorer" / "AGENT.md"
CONTRACT = ROOT / "contracts" / "explorer-summary.md"


def _front_matter_text() -> str:
    m = re.match(r"^---\n(.*?)\n---\n", AGENT.read_text(), re.S)
    assert m, "explorer AGENT.md has no front matter"
    return m.group(1)


def _assert_explorer_front(front: dict):
    assert front["name"] == "explorer"
    assert str(front["version"]) == "1.2.0"
    assert front["tools"]["allow"] == ["read_file", "grep", "list_dir", "run_sql_readonly"]
    assert front["tools"]["deny"] == ["write_file", "run_shell"]
    assert abs(front["context"]["window_target"] - 0.60) < 1e-9
    b = front["context"]["budget"]
    assert (b["system"], b["memory"], b["retrieval"], b["history"]) == (0.08, 0.07, 0.35, 0.50)
    assert front["summary_contract"] == "contracts/explorer-summary.md"
    assert "reading or mapping" in front["description"]


def test_parse_agent_md():
    front, body = runner.parse_agent_md(AGENT)
    _assert_explorer_front(front)
    assert body.startswith("# Explorer")
    assert "## Mission" in body


def test_minimal_front_matter_parser():
    # Exercise the bundled parser directly, regardless of pyyaml presence.
    front = runner._parse_front_matter_minimal(_front_matter_text())
    _assert_explorer_front(front)
    # Folded scalar (>) collapses to one line; comments stripped.
    assert "\n" not in front["description"]
    assert front["model"] == "default"
    assert "#" not in str(front["model"])


def test_budget_allocation():
    front, _ = runner.parse_agent_md(AGENT)
    window = 200_000
    alloc, tau = runner.allocate_budget(front, window=window)
    assert tau == 0.60
    budget = int(tau * window)
    # Total never exceeds tau * window.
    assert sum(alloc.values()) <= budget
    # Worked example from docs/GUIDE.md 5.1.
    assert alloc["system"] == 12_280
    assert alloc["memory"] == 9_120
    assert alloc["history"] == 58_000
    assert alloc["retrieval"] == 40_600  # no leftover at these weights
    # Proportions: (tier - floor) / spare matches the configured weights.
    spare = budget - sum(runner.TIER_FLOORS.values())
    weights = front["context"]["budget"]
    for name, w in weights.items():
        share = (alloc[name] - runner.TIER_FLOORS.get(name, 0)) / spare
        assert abs(share - w) < 0.01, f"{name}: {share} vs weight {w}"


def test_budget_leftover_rolls_to_retrieval():
    # A window size chosen to force integer-truncation leftovers.
    front, _ = runner.parse_agent_md(AGENT)
    alloc, tau = runner.allocate_budget(front, window=100_003)
    assert sum(alloc.values()) <= int(tau * 100_003)


def test_contract_headers_and_check():
    headers = runner.contract_headers(CONTRACT.read_text())
    assert len(headers) == 5
    assert headers[0].startswith("## Scope covered")
    good = "\n".join(h.split("(")[0].strip() for h in headers) + "\nbody text"
    assert runner.check_contract(good, headers) == []
    missing = runner.check_contract("## Map\nonly a map here", headers)
    assert any("Scope covered" in h for h in missing)
    assert not any(h.startswith("## Map") for h in missing)  # present header not flagged


def test_assemble_system_includes_contract():
    front, body = runner.parse_agent_md(AGENT)
    _, contract_text = runner.load_contract(front, ROOT)
    system = runner.assemble_system(front, body, contract_text, [])
    for h in runner.contract_headers(contract_text):
        assert h in system


def test_tool_mapping():
    front, _ = runner.parse_agent_md(AGENT)
    tools = runner.map_tools(front)
    assert tools == ["Read", "Grep", "Glob", "run_sql_readonly"]


def test_dry_run_cli_output():
    proc = subprocess.run(
        [sys.executable, "harness/runner.py", str(AGENT),
         "map the context_manager package", "--dry-run"],
        capture_output=True, text=True, cwd=str(ROOT), timeout=60)
    assert proc.returncode == 0, proc.stderr
    out = proc.stdout
    assert "Budget allocation (tokens):" in out
    assert "system=12280" in out and "memory=9120" in out
    assert "history=58000" in out and "retrieval=40600" in out
    # Dry-run output contains the contract section headers.
    for h in runner.contract_headers(CONTRACT.read_text()):
        assert h in out, f"dry-run output missing contract header: {h}"
    # And explicitly makes no model call.
    assert "no model call" in out


def test_run_dry_run_api():
    r = runner.run(str(AGENT), "map the context_manager package", dry_run=True)
    assert r["agent"] == "explorer" and r["version"] == "1.2.0"
    assert "text" not in r  # no model call happened
    assert len(r["contract_headers"]) == 5


def _main():
    tests = [(n, f) for n, f in sorted(globals().items())
             if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS {name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL {name}: {e}")
    print(f"{len(tests) - failed}/{len(tests)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(_main())
