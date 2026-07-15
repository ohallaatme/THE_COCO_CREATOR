"""Pattern selection (docs/PATTERNS.md) as code: deterministic decision tree
over six task features, with composition flags."""
from dataclasses import dataclass

@dataclass
class TaskFeatures:
    decomposability: float   # D
    independence: float      # I
    structure: float         # S
    ambiguity: float         # A
    quality_criticality: float  # Q
    breadth: float           # B (subtasks/8, capped at 1.0)
    multi_session: bool = False
    contributors: int = 1

@dataclass
class PatternChoice:
    base: str
    router_front: bool = False
    evaluator_wrap: bool = False
    hierarchical: bool = False
    blackboard: bool = False
    notes: list = None

def select_pattern(f: TaskFeatures) -> PatternChoice:
    notes = []
    if f.decomposability < 0.3:
        base = "single"
        notes.append("D<0.3: not usefully decomposable")
    elif f.structure >= 0.7 and f.independence < 0.5:
        base = "pipeline"
        notes.append("S>=0.7, I<0.5: known dependent stages")
    elif f.independence >= 0.7:
        base = "parallel"
        notes.append("I>=0.7: run CONCURRENCY payoff test before fan-out")
    else:
        base = "orchestrator-workers"
        notes.append("decomposable, structure unknown until seen")
    c = PatternChoice(base=base, notes=notes)
    if f.ambiguity >= 0.7:
        c.router_front = True; notes.append("A>=0.7: router in front")
    if f.quality_criticality >= 0.7:
        c.evaluator_wrap = True; notes.append("Q>=0.7: evaluator-optimizer wrap")
    if f.breadth >= 0.8 and f.decomposability >= 0.5 and base in ("parallel", "orchestrator-workers"):
        c.hierarchical = True; notes.append("B>=0.8 & subtask D>=0.5: hierarchical (depth cap 2)")
    if f.multi_session and f.contributors > 3:
        c.blackboard = True; notes.append("long horizon + >3 contributors: blackboard state (justify in DECISIONS.md)")
    return c
