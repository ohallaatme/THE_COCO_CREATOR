"""Snowflake Cortex embeddings (BUILD_PLAN 1.2).

Wraps SNOWFLAKE.CORTEX.EMBED_TEXT_1024 as the pluggable `embed` callable
for context_manager.scoring.fused_scores. Read-only (G0): a single SELECT
with bind parameters, never string interpolation. SNOWFLAKE_HOME resolves
the same way .cortex/tools/sql_tools.py does: the caller's env var wins,
else the repo root (where connections.toml lives in a live checkout).

This module imports without snowflake-connector-python installed; the
connector is imported lazily inside the query path. When the connector or
connections.toml is unavailable, get_embedder() returns None, which wires
fused_scores' existing lexical fallback (scoring.py falls back to token
overlap when embed is None) — the fallback lives there, not here.
"""
import json
import os
import sys
from pathlib import Path
from typing import Callable, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]

SQL = "SELECT SNOWFLAKE.CORTEX.EMBED_TEXT_1024(?, ?)"
DEFAULT_MODEL = "snowflake-arctic-embed-l-v2.0"
# Tried in order if Snowflake rejects the requested model name. (Note:
# e5-base-v2 is a 768-dim model and will likely be rejected by the 1024
# function too; it is kept as a last resort per the build plan.)
ALTERNATIVE_MODELS = ["voyage-multilingual-2", "nv-embed-qa-4", "e5-base-v2"]

# The model that most recently served a successful embed() call.
last_model: Optional[str] = None


def _resolve_snowflake_home() -> None:
    """Same resolution as sql_tools.py: honor an existing SNOWFLAKE_HOME,
    else point at the repo root."""
    os.environ.setdefault("SNOWFLAKE_HOME", str(ROOT))


def _connector_available() -> bool:
    try:
        import snowflake.connector  # noqa: F401
        return True
    except Exception:
        return False


def _connections_resolvable() -> bool:
    """True when a connections.toml is findable where the connector will
    look: $SNOWFLAKE_HOME, the repo root, or ~/.snowflake."""
    candidates = []
    if os.environ.get("SNOWFLAKE_HOME"):
        candidates.append(Path(os.environ["SNOWFLAKE_HOME"]))
    candidates += [ROOT, Path.home() / ".snowflake"]
    return any((c / "connections.toml").exists() for c in candidates)


def _parse_vector(value) -> list[float]:
    """The connector returns VECTOR results as a list, or as a JSON string
    depending on version/result format. Normalize to list[float]."""
    if isinstance(value, (bytes, bytearray)):
        value = value.decode()
    if isinstance(value, str):
        value = json.loads(value)
    return [float(x) for x in value]


def _run_queries(sql_params: list[tuple[str, tuple]], connection: str) -> list:
    """Execute read-only queries on one connection; return the first column
    of the first row of each. qmark paramstyle: bind parameters only."""
    _resolve_snowflake_home()
    import snowflake.connector
    conn = snowflake.connector.connect(
        connection_name=connection, paramstyle="qmark",
        login_timeout=300, external_browser_timeout=240, network_timeout=120)
    try:
        cur = conn.cursor()
        out = []
        for sql, params in sql_params:
            cur.execute(sql, params)
            row = cur.fetchone()
            out.append(row[0] if row else None)
        return out
    finally:
        conn.close()


def _looks_like_model_error(exc: Exception) -> bool:
    msg = str(exc).lower()
    return any(s in msg for s in ("model", "unknown", "invalid identifier",
                                  "not supported", "unsupported"))


def embed(texts, model: str = DEFAULT_MODEL, connection: str = "master_ro",
          alternatives: Sequence[str] = tuple(ALTERNATIVE_MODELS),
          _runner: Optional[Callable] = None) -> list[list[float]]:
    """Embed texts via SNOWFLAKE.CORTEX.EMBED_TEXT_1024 (read-only, G0).

    texts: a string or list of strings. Returns list[list[float]] (one
    1024-dim vector per input, in order). One bound query per text on a
    single connection — simple and read-only.

    If Snowflake rejects the model name, the error is surfaced on stderr
    and the alternatives are tried in order; module attribute `last_model`
    records which model actually served the call. Non-model errors
    (auth, network, SQL) raise immediately.

    _runner: test seam; a callable(sql_params_list, connection) replacing
    the live Snowflake round-trip.
    """
    global last_model
    if isinstance(texts, str):
        texts = [texts]
    texts = list(texts)
    if not texts:
        return []
    runner = _runner or _run_queries
    tried = []
    to_try = [model] + [m for m in alternatives if m != model]
    for m in to_try:
        try:
            raw = runner([(SQL, (m, t)) for t in texts], connection)
            vectors = [_parse_vector(v) for v in raw]
            if m != model:
                print(f"[embeddings] model '{model}' rejected; using '{m}'",
                      file=sys.stderr)
            last_model = m
            return vectors
        except Exception as e:
            if _looks_like_model_error(e) and m != to_try[-1]:
                tried.append((m, str(e)[:200]))
                print(f"[embeddings] model '{m}' failed: {str(e)[:200]} — "
                      f"trying next alternative", file=sys.stderr)
                continue
            if tried:
                detail = "; ".join(f"{mm}: {err}" for mm, err in tried)
                raise RuntimeError(
                    f"embed() failed for all models tried ({detail}); "
                    f"final model '{m}' error: {e}") from e
            raise
    raise RuntimeError("embed(): no models to try")  # unreachable


def get_embedder(prefer: str = "cortex", connection: str = "master_ro",
                 model: str = DEFAULT_MODEL) -> Optional[Callable[[str], list[float]]]:
    """Return an embed callable suitable for fused_scores(embed=...).

    prefer='cortex': when the connector imports AND a connections.toml is
    resolvable, returns a text -> vector callable over Cortex (with a small
    per-text cache, since fused_scores embeds the query repeatedly).
    Otherwise returns None — which IS the wiring for the existing lexical
    fallback: scoring.fused_scores(embed=None) uses its built-in token-
    overlap channel. Any other `prefer` value returns None directly.
    """
    if prefer != "cortex":
        return None
    if not (_connector_available() and _connections_resolvable()):
        return None
    cache: dict[str, list[float]] = {}

    def _embed_one(text: str) -> list[float]:
        if text not in cache:
            cache[text] = embed([text], model=model, connection=connection)[0]
        return cache[text]

    return _embed_one
