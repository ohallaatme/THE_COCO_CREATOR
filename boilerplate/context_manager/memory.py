"""Long-term memory lifecycle (design doc 6): markdown notes with front
matter; retention scoring, promotion, archive eviction, dedup-on-write."""
import math, os, re, time
from dataclasses import dataclass, field
from typing import Callable, Optional
from .scoring import Item, fused_scores, _tok
from .selector import select, _jaccard
from .tokens import estimate

FM = re.compile(r"^---\n(.*?)\n---\n(.*)$", re.S)

@dataclass
class Note:
    id: str
    text: str
    importance: float = 0.5
    created: float = field(default_factory=time.time)
    last_used: float = field(default_factory=time.time)
    uses: int = 0
    tags: list[str] = field(default_factory=list)

    def retention(self, w_rec=0.3, w_imp=0.5, w_use=0.2,
                  half_life_hours=72.0, n_max=20) -> float:
        age_h = (time.time() - self.last_used) / 3600
        lam = math.log(2) / half_life_hours
        rec = math.exp(-lam * age_h)
        use = math.log(1 + self.uses) / math.log(1 + n_max)
        return w_rec * rec + w_imp * self.importance + w_use * use

class MemoryStore:
    def __init__(self, root=".cortex/state/memory",
                 dedup_threshold=0.92, evict_floor=0.15,
                 sim: Optional[Callable[[str, str], float]] = None):
        self.root, self.archive = root, os.path.join(root, "archive")
        os.makedirs(self.archive, exist_ok=True)
        self.dedup_threshold, self.evict_floor = dedup_threshold, evict_floor
        self.sim = sim or _jaccard

    # -- persistence ---------------------------------------------------
    def _path(self, note_id: str) -> str:
        return os.path.join(self.root, f"{note_id}.md")

    def save(self, n: Note) -> None:
        fm = (f"---\nimportance: {n.importance}\ncreated: {n.created}\n"
              f"last_used: {n.last_used}\nuses: {n.uses}\ntags: [{', '.join(n.tags)}]\n---\n")
        with open(self._path(n.id), "w") as f:
            f.write(fm + n.text.strip() + "\n")

    def load_all(self) -> list[Note]:
        notes = []
        for fn in os.listdir(self.root):
            if not fn.endswith(".md"):
                continue
            m = FM.match(open(os.path.join(self.root, fn)).read())
            if not m:
                continue
            meta = dict(re.findall(r"(\w+): (.+)", m.group(1)))
            notes.append(Note(
                id=fn[:-3], text=m.group(2).strip(),
                importance=float(meta.get("importance", 0.5)),
                created=float(meta.get("created", time.time())),
                last_used=float(meta.get("last_used", time.time())),
                uses=int(meta.get("uses", 0)),
                tags=[t.strip() for t in meta.get("tags", "[]").strip("[]").split(",") if t.strip()]))
        return notes

    # -- lifecycle -----------------------------------------------------
    def write(self, note: Note) -> Note:
        """Dedup-on-write: above threshold, refresh the existing note instead."""
        for existing in self.load_all():
            if self.sim(existing.text, note.text) >= self.dedup_threshold:
                existing.uses += 1; existing.last_used = time.time()
                self.save(existing)
                return existing
        self.save(note)
        return note

    def evict(self, **retention_kwargs) -> list[str]:
        """Demote (never delete) notes below the floor; returns demoted ids."""
        demoted = []
        for n in self.load_all():
            if n.retention(**retention_kwargs) < self.evict_floor:
                os.rename(self._path(n.id), os.path.join(self.archive, f"{n.id}.md"))
                demoted.append(n.id)
        return demoted

    def inject(self, task_brief: str, budget_tokens: int,
               embed=None, **fusion_kwargs) -> list[Note]:
        """Fill the T2 tier: score notes against the brief, select under budget,
        and bump usage counters on the winners."""
        notes = self.load_all()
        items = [Item(id=n.id, text=n.text, cost=estimate(n.text),
                      age_hours=(time.time() - n.last_used) / 3600) for n in notes]
        scores = fused_scores(task_brief, items, embed=embed, **fusion_kwargs)
        chosen_ids = {i.id for i in select(items, scores, budget_tokens)}
        out = []
        for n in notes:
            if n.id in chosen_ids:
                n.uses += 1; n.last_used = time.time(); self.save(n); out.append(n)
        return out
