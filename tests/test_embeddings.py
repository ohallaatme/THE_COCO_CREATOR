#!/usr/bin/env python3
"""Tests for context_manager/embeddings.py. Plain python3-runnable (no
pytest, no snowflake-connector-python required):
    python3 tests/test_embeddings.py
Also collectible by pytest."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import context_manager.embeddings as E  # noqa: E402
from context_manager.scoring import Item, fused_scores  # noqa: E402


def test_module_imports_without_connector():
    # Prove the module (and get_embedder's fallback path) works when the
    # connector import fails, by blocking it in a subprocess.
    code = (
        "import sys; sys.modules['snowflake'] = None;"
        f"sys.path.insert(0, {str(ROOT)!r});"
        "import context_manager.embeddings as E;"
        "assert not E._connector_available();"
        "assert E.get_embedder(prefer='cortex') is None;"
        "print('ok')"
    )
    proc = subprocess.run([sys.executable, "-c", code],
                          capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ok"


def test_get_embedder_fallback_wiring():
    # Non-cortex preference always wires the lexical fallback (None ->
    # fused_scores uses its built-in token-overlap channel).
    assert E.get_embedder(prefer="lexical") is None
    # Cortex preference: either a callable (connector + connections.toml
    # resolve on this machine) or None (fallback). Both are valid states.
    emb = E.get_embedder(prefer="cortex")
    assert emb is None or callable(emb)


def test_offline_lexical_fallback_scores():
    # The wired fallback: fused_scores with embed=None returns one score
    # vector entry per item, and ranks the relevant item first.
    items = [
        Item(id="a", text="wooden puppet carved by Geppetto", cost=8),
        Item(id="b", text="quarterly revenue dashboard for finance", cost=8),
    ]
    scores = fused_scores("wooden puppet", items, embed=None)
    assert len(scores) == 2
    assert all(isinstance(s, float) for s in scores)
    assert scores[0] > scores[1]


def test_embed_uses_bind_parameters_and_batches():
    seen = {}

    def fake_runner(sql_params, connection):
        seen["sql_params"] = sql_params
        seen["connection"] = connection
        return ["[0.1, 0.2, 0.3]"] * len(sql_params)

    vecs = E.embed(["wooden puppet", "real boy"], _runner=fake_runner)
    assert vecs == [[0.1, 0.2, 0.3], [0.1, 0.2, 0.3]]
    assert seen["connection"] == "master_ro"
    assert len(seen["sql_params"]) == 2  # one bound query per text
    for sql, params in seen["sql_params"]:
        assert sql == E.SQL and "?" in sql          # bind placeholders,
        assert params[0] == E.DEFAULT_MODEL          # never interpolation:
        assert params[1] in ("wooden puppet", "real boy")
        assert params[1] not in sql
    assert E.last_model == E.DEFAULT_MODEL


def test_embed_accepts_single_string_and_parses_native_lists():
    def fake_runner(sql_params, connection):
        return [[1.0, 2.0]] * len(sql_params)  # connector-native VECTOR

    vecs = E.embed("just one", _runner=fake_runner)
    assert vecs == [[1.0, 2.0]]


def test_model_fallback_on_rejection():
    calls = []

    def fake_runner(sql_params, connection):
        model = sql_params[0][1][0]
        calls.append(model)
        if model == "bad-model":
            raise RuntimeError("unknown model 'bad-model'")
        return ["[9.0]"] * len(sql_params)

    vecs = E.embed(["x"], model="bad-model",
                   alternatives=["voyage-multilingual-2"], _runner=fake_runner)
    assert vecs == [[9.0]]
    assert calls == ["bad-model", "voyage-multilingual-2"]
    assert E.last_model == "voyage-multilingual-2"


def test_all_models_rejected_raises_clearly():
    def fake_runner(sql_params, connection):
        raise RuntimeError(f"unknown model '{sql_params[0][1][0]}'")

    try:
        E.embed(["x"], model="bad-1", alternatives=["bad-2"], _runner=fake_runner)
    except RuntimeError as e:
        assert "bad-1" in str(e) and "bad-2" in str(e)
    else:
        raise AssertionError("expected RuntimeError when every model fails")


def test_non_model_errors_raise_immediately():
    calls = []

    def fake_runner(sql_params, connection):
        calls.append(sql_params[0][1][0])
        raise RuntimeError("250001: could not connect to Snowflake backend")

    try:
        E.embed(["x"], _runner=fake_runner)
    except RuntimeError as e:
        assert "could not connect" in str(e)
    else:
        raise AssertionError("expected RuntimeError")
    assert len(calls) == 1  # no pointless model retries on a network error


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
