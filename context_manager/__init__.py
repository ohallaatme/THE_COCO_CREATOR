"""Context manager: budgets, fused scoring, MMR selection, compaction
triggering, memory lifecycle, and pattern selection.
Implements the algorithms in docs/ (design doc sections 5-6) with no hard
dependencies; embeddings are pluggable."""
from .budget import allocate
from .scoring import fused_scores, Item
from .selector import select
from .compactor import CompactionGovernor, SKELETON
from .memory import MemoryStore, Note
from .patterns import select_pattern, TaskFeatures
from .envelopes import make_envelope, validate, send, ack, read_inbox
