#!/usr/bin/env python3
"""score — colored rollup for the knowledge-representation rubric (SKILL.md).

Each dimension scores 0.0-1.0 toward exactly one tier; chips print in the
tier's team hue (canonical: .cortex/team/TEAM.md; ANSI conventions mirror
.cortex/tools/report.py). Rollup rule: recommend the argmax of per-tier
totals, but ESCALATE (amber) when margin(top - second) < 1.0 or the winner
holds < 50% of the grand total.

Usage:
  score.py --dim name=score:tier[:justification] [--dim ...]
  score.py --json dims.json      # [{"name","score","tier","why"?}, ...]
  [--modifier tier:reason]       # governance modifier — note only, never scored
  [--color auto|always|never]

Exit codes: 0 decided, 4 amber/escalate, 2 usage error. Stdlib only.
"""
import argparse
import json
import sys

# Team palette (ANSI-256). Canonical source: .cortex/team/TEAM.md.
GREEN = 71    # builder   #4C9A6A — semantic view
SKY = 68      # explorer  #4F86C6 — knowledge graph
VIOLET = 97   # reviewer  #7C5CBF — full ontology
AMBER = 214   # Geppetto  #E8A33D — mixed / escalate

TIERS = {"semantic-view": GREEN, "knowledge-graph": SKY, "ontology": VIOLET}
ALIASES = {
    "sv": "semantic-view", "semantic_view": "semantic-view",
    "semantic-view": "semantic-view", "view": "semantic-view",
    "kg": "knowledge-graph", "graph": "knowledge-graph",
    "knowledge_graph": "knowledge-graph", "knowledge-graph": "knowledge-graph",
    "onto": "ontology", "ontology": "ontology", "owl": "ontology",
}

MARGIN_MIN = 1.0   # top - second below this -> amber
SHARE_MIN = 0.5    # winner share of grand total below this -> amber

USE_COLOR = sys.stdout.isatty()


def c(text, code, bold=False):
    if not USE_COLOR:
        return str(text)
    prefix = "\x1b[1m" if bold else ""
    return f"{prefix}\x1b[38;5;{code}m{text}\x1b[0m"


class SpecError(ValueError):
    pass


def canon_tier(raw: str) -> str:
    tier = ALIASES.get(raw.strip().lower())
    if tier is None:
        raise SpecError(f"unknown tier {raw!r} (use sv|kg|onto)")
    return tier


def parse_dim(spec: str) -> dict:
    """'name=score:tier[:justification]' -> {name, score, tier, why}."""
    name, eq, rest = spec.partition("=")
    if not eq or not name.strip():
        raise SpecError(f"bad --dim {spec!r} (want name=score:tier[:why])")
    parts = rest.split(":", 2)
    if len(parts) < 2:
        raise SpecError(f"bad --dim {spec!r} (want name=score:tier[:why])")
    return validate_dim(name.strip(), parts[0], parts[1],
                        parts[2] if len(parts) > 2 else "")


def validate_dim(name, score, tier, why="") -> dict:
    try:
        score = float(score)
    except (TypeError, ValueError):
        raise SpecError(f"{name}: score {score!r} is not a number")
    if not 0.0 <= score <= 1.0:
        raise SpecError(f"{name}: score {score} out of range 0.0-1.0")
    return {"name": name, "score": score, "tier": canon_tier(str(tier)),
            "why": str(why or "")}


def roll_up(dims: list) -> dict:
    """Totals per tier + amber decision per SKILL.md 'Rollup'."""
    totals = {t: 0.0 for t in TIERS}
    for d in dims:
        totals[d["tier"]] += d["score"]
    ranked = sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    winner, top = ranked[0]
    second = ranked[1][1]
    grand = sum(totals.values())
    margin = top - second
    share = top / grand if grand else 0.0
    reasons = []
    if grand == 0:
        reasons.append("no weight scored")
    if margin < MARGIN_MIN:
        reasons.append(f"margin {margin:.1f} < {MARGIN_MIN}")
    if share < SHARE_MIN:
        reasons.append(f"winner share {share:.0%} < {SHARE_MIN:.0%}")
    return {"totals": totals, "winner": winner, "margin": margin,
            "share": share, "amber": bool(reasons), "reasons": reasons}


def main(argv=None):
    global USE_COLOR
    p = argparse.ArgumentParser(prog="score",
                                description=__doc__.splitlines()[0])
    p.add_argument("--dim", action="append", default=[],
                   metavar="name=score:tier[:why]")
    p.add_argument("--json", metavar="FILE",
                   help="JSON list of {name, score, tier, why?}")
    p.add_argument("--modifier", metavar="tier:reason",
                   help="governance modifier (note only, never scored)")
    p.add_argument("--color", choices=("auto", "always", "never"),
                   default="auto")
    a = p.parse_args(argv)
    if a.color != "auto":
        USE_COLOR = a.color == "always"

    try:
        dims = [parse_dim(s) for s in a.dim]
        if a.json:
            with open(a.json) as f:
                for row in json.load(f):
                    dims.append(validate_dim(row.get("name", ""),
                                             row.get("score"),
                                             row.get("tier", ""),
                                             row.get("why", "")))
        if not dims:
            raise SpecError("no dimensions given (--dim or --json)")
        modifier = None
        if a.modifier:
            tier, sep, reason = a.modifier.partition(":")
            if not sep or not reason.strip():
                raise SpecError(f"bad --modifier {a.modifier!r} (want tier:reason)")
            modifier = (canon_tier(tier), reason.strip())
    except (SpecError, OSError, json.JSONDecodeError) as e:
        print(f"score: {e}", file=sys.stderr)
        return 2

    print(c(f"Knowledge-representation rollup — {len(dims)} dimensions",
            AMBER, bold=True))
    if len(dims) != 8:
        print(c(f"note: rubric defines 8 dimensions, {len(dims)} scored", AMBER))
    width = max(len(d["name"]) for d in dims)
    for d in dims:
        code = TIERS[d["tier"]]
        print(f"  {c('■', code)} {d['name'].ljust(width)}  "
              f"{d['score']:.1f} → {c(d['tier'].ljust(15), code)}  {d['why']}")

    r = roll_up(dims)
    totals = "  |  ".join(
        f"{c(t, TIERS[t], bold=(t == r['winner']))} {v:.1f}"
        + (f" ({r['share']:.0%})" if t == r["winner"] else "")
        for t, v in sorted(r["totals"].items(),
                           key=lambda kv: kv[1], reverse=True))
    print(f"Totals: {totals}")
    if modifier:
        print(f"Modifier (governance, not scored): nudges "
              f"{c(modifier[0], TIERS[modifier[0]])} — {modifier[1]}")
    if r["amber"]:
        print(c(f"Recommendation: ESCALATE (amber) — {'; '.join(r['reasons'])}; "
                f"HITL per docs/HITL.md", AMBER, bold=True))
        return 4
    print(f"Recommendation: "
          f"{c(r['winner'], TIERS[r['winner']], bold=True)} "
          f"({r['share']:.0%} of weight, margin {r['margin']:.1f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
