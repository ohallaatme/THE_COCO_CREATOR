"""Tier budget allocation: floors plus proportional fill (design doc 5.1)."""
from dataclasses import dataclass, field

@dataclass
class Tier:
    name: str
    weight: float          # share of budget above floors
    floor: int = 0         # minimum tokens; T1 floor should equal its full size

def allocate(window: int, utilization_target: float, tiers: list[Tier]) -> dict[str, int]:
    """B = tau*W; B_k = f_k + w_k/sum(w) * (B - sum(f)). Unused rolls to 'retrieval'."""
    budget = int(window * utilization_target)
    floors = sum(t.floor for t in tiers)
    if floors > budget:
        raise ValueError(f"floors ({floors}) exceed budget ({budget}); lower floors or raise target")
    spare = budget - floors
    wsum = sum(t.weight for t in tiers) or 1.0
    out = {t.name: t.floor + int(spare * t.weight / wsum) for t in tiers}
    leftover = budget - sum(out.values())
    if leftover > 0:
        out["retrieval"] = out.get("retrieval", 0) + leftover
    return out
