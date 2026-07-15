#!/usr/bin/env python3
"""Tests for context_manager.envelopes — plain asserts, no test framework.
Run: python3 tests/test_envelopes.py"""
import json, os, shutil, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from context_manager.envelopes import (
    make_envelope, validate, send, ack, read_inbox, REQUIRED, TYPES)

def expect_error(fn, fragment):
    try:
        fn()
    except ValueError as e:
        assert fragment in str(e), f"expected {fragment!r} in error, got: {e}"
        return
    raise AssertionError(f"expected ValueError mentioning {fragment!r}")

def test_make_and_validate():
    t = make_envelope("coder", "coco", "task",
                      {"pointers": [f"{ROOT}/docs/A2A-PROTOCOL.md"]},
                      contract="contracts/explorer-summary.md",
                      priority=2, token_budget=1500)
    for k in REQUIRED:
        assert t[k], f"missing {k}"
    assert t["ts"].endswith("Z") and "T" in t["ts"]
    assert t["id"] != make_envelope("coder", "coco", "event", {})["id"]
    assert validate(t) is t

def test_validate_errors():
    ok = make_envelope("a", "b", "event", {"x": 1})
    expect_error(lambda: validate({k: v for k, v in ok.items() if k != "from"}),
                 "missing required field")
    expect_error(lambda: validate(dict(ok, type="query")), "not in")
    expect_error(lambda: make_envelope("a", "b", "task", {}), "contract")
    expect_error(lambda: validate(dict(ok, priority=3)), "priority")
    expect_error(lambda: validate(dict(ok, priority="high")), "priority")
    expect_error(lambda: validate(dict(ok, payload="big blob")), "payload")

def test_schema_agreement():
    """The helper's required-field set must match contracts/envelope.schema.json."""
    with open(os.path.join(ROOT, "contracts", "envelope.schema.json")) as f:
        schema = json.load(f)
    assert set(REQUIRED) == set(schema["required"]), (
        f"REQUIRED {sorted(REQUIRED)} != schema {sorted(schema['required'])}")
    assert TYPES == set(schema["properties"]["type"]["enum"])

def test_roundtrip_and_dedupe():
    root = tempfile.mkdtemp(prefix="a2a-")
    try:
        task = make_envelope("coder", "coco", "task", {"question": "ping"},
                             contract="contracts/explorer-summary.md")
        path = send(task, root=root)
        assert path == os.path.join(root, ".cortex", "state", "messages",
                                    "coco", "inbox", f"{task['id']}.json")
        assert json.load(open(path))["id"] == task["id"]

        ack_path = ack(task, "coco", root=root)
        ack_env = json.load(open(ack_path))
        assert ack_env["type"] == "ack"
        assert ack_env["to"] == "coder" and ack_env["from"] == "coco"
        assert ack_env["correlation_id"] == task["id"]

        assert [e["id"] for e in read_inbox("coco", root=root)] == [task["id"]]
        assert [e["id"] for e in read_inbox("coder", root=root)] == [ack_env["id"]]
        assert read_inbox("nobody", root=root) == []

        # at-least-once: a redelivered copy (same id, new file) dedupes
        shutil.copy(path, path.replace(".json", ".redelivered.json"))
        assert len(read_inbox("coco", root=root)) == 1
        # and a persistent seen set dedupes across calls
        seen = set()
        assert len(read_inbox("coco", root=root, seen=seen)) == 1
        assert read_inbox("coco", root=root, seen=seen) == []
    finally:
        shutil.rmtree(root)

if __name__ == "__main__":
    for name, fn in sorted({k: v for k, v in globals().items()
                            if k.startswith("test_")}.items()):
        fn()
        print(f"{name}: PASS")
    print("all envelope tests passed")
