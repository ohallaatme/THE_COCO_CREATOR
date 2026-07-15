"""Budgeted greedy selection with MMR redundancy penalty (design doc 5.3).
d* = argmax [theta*score(d) - (1-theta)*max_sim_to_selected] / cost^rho,
subject to total cost <= budget; stop when marginal gain < eps * first gain."""
from typing import Callable, Optional, Sequence
from .scoring import Item, _tok

def _jaccard(a: str, b: str) -> float:
    sa, sb = set(_tok(a)), set(_tok(b))
    return len(sa & sb) / (len(sa | sb) or 1)

def select(items: list[Item], scores: list[float], budget: int,
           theta: float = 0.7, rho: float = 1.0, eps: float = 0.05,
           sim: Optional[Callable[[str, str], float]] = None) -> list[Item]:
    sim = sim or _jaccard
    chosen: list[Item] = []
    remaining = list(zip(items, scores))
    spent, first_gain = 0, None
    while remaining:
        best, best_gain, best_i = None, float("-inf"), -1
        for i, (it, sc) in enumerate(remaining):
            if spent + it.cost > budget:
                continue
            redundancy = max((sim(it.text, c.text) for c in chosen), default=0.0)
            gain = (theta * sc - (1 - theta) * redundancy) / (it.cost ** rho or 1)
            if gain > best_gain:
                best, best_gain, best_i = it, gain, i
        if best is None:
            break
        if first_gain is None:
            first_gain = best_gain
        elif first_gain > 0 and best_gain < eps * first_gain:
            break  # unfilled budget beats weak context
        chosen.append(best); spent += best.cost; remaining.pop(best_i)
    return chosen
