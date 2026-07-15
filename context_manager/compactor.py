"""Compaction governor (design doc 5.4): two-condition trigger with
hysteresis (numeric arms; semantic boundary fires) + anchored skeleton."""
from dataclasses import dataclass

SKELETON = """## Objective (verbatim - never re-summarize the goal)
{objective}

## State
{state}

## Decisions made
{decisions}

## Failed approaches
{failed}

## Open questions
{open_questions}

## Next step
{next_step}
"""

@dataclass
class CompactionGovernor:
    u_high: float = 0.75
    u_low: float = 0.40
    armed: bool = False

    def observe(self, tokens_used: int, window: int) -> None:
        u = tokens_used / window
        if u >= self.u_high:
            self.armed = True
        elif u < self.u_low:
            self.armed = False   # hysteresis: disarm only below the low bound

    def should_compact(self, at_semantic_boundary: bool) -> bool:
        """Numeric condition arms; semantic condition fires. Both required."""
        return self.armed and at_semantic_boundary

    def target_tokens(self, window: int) -> int:
        return int(self.u_low * window)

def render_skeleton(objective: str, state: str, decisions: list[str],
                    failed: list[str], open_questions: list[str], next_step: str) -> str:
    j = lambda xs: "\n".join(f"- {x}" for x in xs) or "- (none)"
    return SKELETON.format(objective=objective.strip(), state=state.strip() or "(none)",
                           decisions=j(decisions), failed=j(failed),
                           open_questions=j(open_questions), next_step=next_step.strip())
