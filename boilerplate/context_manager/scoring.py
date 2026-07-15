"""Fused relevance scoring (design doc 5.2):
score(d) = (a*emb + b*bm25 + g*entity) * exp(-lambda*age), channels min-max
normalized over the candidate set. Embeddings pluggable; lexical fallback."""
import math, re
from dataclasses import dataclass, field
from typing import Callable, Optional, Sequence

IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_./]{2,}")
WORD = re.compile(r"[a-z0-9]+")

@dataclass
class Item:
    id: str
    text: str
    cost: int                       # tokens
    age_hours: float = 0.0
    meta: dict = field(default_factory=dict)

def _tok(t: str) -> list[str]:
    return WORD.findall(t.lower())

def _bm25(query: list[str], docs: list[list[str]], k1=1.5, b=0.75) -> list[float]:
    n = len(docs)
    avgdl = (sum(len(d) for d in docs) / n) if n else 1.0
    df: dict[str, int] = {}
    for d in docs:
        for w in set(d):
            df[w] = df.get(w, 0) + 1
    scores = []
    for d in docs:
        tf: dict[str, int] = {}
        for w in d:
            tf[w] = tf.get(w, 0) + 1
        s = 0.0
        for q in query:
            if q not in tf:
                continue
            idf = math.log(1 + (n - df.get(q, 0) + 0.5) / (df.get(q, 0) + 0.5))
            s += idf * tf[q] * (k1 + 1) / (tf[q] + k1 * (1 - b + b * len(d) / avgdl))
        scores.append(s)
    return scores

def _entity_overlap(query: str, text: str) -> float:
    qe, te = set(IDENT.findall(query)), set(IDENT.findall(text))
    return len(qe & te) / len(qe) if qe else 0.0

def _cos(a: Sequence[float], b: Sequence[float]) -> float:
    num = sum(x * y for x, y in zip(a, b))
    da = math.sqrt(sum(x * x for x in a)); db = math.sqrt(sum(y * y for y in b))
    return num / (da * db) if da and db else 0.0

def _minmax(xs: list[float]) -> list[float]:
    lo, hi = min(xs), max(xs)
    return [0.0] * len(xs) if hi == lo else [(x - lo) / (hi - lo) for x in xs]

def fused_scores(query: str, items: list[Item],
                 embed: Optional[Callable[[str], Sequence[float]]] = None,
                 alpha=0.5, beta=0.3, gamma=0.2,
                 half_life_hours: float = 72.0) -> list[float]:
    """Returns one score per item, aligned with `items`.
    `embed`: e.g. a wrapper over SNOWFLAKE.CORTEX.EMBED_TEXT_768. If None,
    the embedding channel falls back to Jaccard token overlap (lexical)."""
    if not items:
        return []
    qtok = _tok(query)
    bm = _minmax(_bm25(qtok, [_tok(i.text) for i in items]))
    ent = _minmax([_entity_overlap(query, i.text) for i in items])
    if embed is not None:
        qv = embed(query)
        emb = _minmax([_cos(qv, embed(i.text)) for i in items])
    else:
        qs = set(qtok)
        emb = _minmax([len(qs & set(_tok(i.text))) / (len(qs | set(_tok(i.text))) or 1) for i in items])
    lam = math.log(2) / max(half_life_hours, 1e-6)
    return [(alpha * e + beta * b + gamma * g) * math.exp(-lam * it.age_hours)
            for e, b, g, it in zip(emb, bm, ent, items)]
