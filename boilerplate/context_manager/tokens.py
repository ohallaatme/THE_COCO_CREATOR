"""Token estimation. Pluggable; default heuristic ~4 chars/token."""
from typing import Callable

def estimate(text: str) -> int:
    return max(1, len(text) // 4)

TokenCounter = Callable[[str], int]
