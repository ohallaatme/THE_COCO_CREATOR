#!/usr/bin/env python3
"""Derive the instance-dashboard template from a marked-up Geppetto dashboard.

Reads a source HTML page containing `tpl:block` marker comments, replaces the
five marked regions with `{{BLOCK:<name>}}` tokens, applies an exact-string
replacement table (longest needle first) to the remainder, and writes
`templates/dashboard.template.html` + `templates/tokens.json`.

Fail-loud guarantees:
  1. a missing or unbalanced marker exits 1 naming the block;
  2. a zero-match needle (or one below its expected minimum count) exits 1;
  3. after substitution, any leftover instance string
     (THE_COCO_CREATOR|THE_CREATOR|Geppetto|Pinocchio|THE_MASTER|ohallaatme, case-insensitive)
     exits 1 with line numbers;
  4. the CSS classes the lineage partial relies on are sanity-checked
     (warning only);
  5. reruns on an unchanged source are byte-identical (deterministic output,
     fixed snapshot note - no runtime timestamps).

stdlib only. Usage:
  python3 tools/make_template.py [--source docs/index.html]
                                 [--out-template templates/dashboard.template.html]
                                 [--out-tokens templates/tokens.json]
"""
import argparse
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Provenance of the derivation source. Fixed string (not a runtime date) so
# regeneration on an unchanged source stays byte-identical.
SNAPSHOT = "main @ open runtime-agnostic edition (spawned from origin b6945fd, 2026-07-14)"
HEADER_COMMENT = (
    "<!-- GENERATED FILE - do not edit by hand.\n"
    "     Derived by tools/make_template.py from docs/index.html\n"
    f"     (source: {SNAPSHOT}).\n"
    "     Regenerate: python3 tools/make_template.py --source <page> -->"
)

# The five marked regions. Markers are inert comments in the source page:
#   HTML: <!-- tpl:block NAME --> ... <!-- tpl:endblock NAME -->
#   JS:   /* tpl:block NAME */    ... /* tpl:endblock NAME */  (bare
#         "/* tpl:endblock */" is accepted too)
BLOCKS = ["about-intro", "readout", "lineage", "lineage-data", "persona-panel"]

# Exact-string replacement table applied to the remainder (blocks already
# tokenized). Applied longest-needle-first. Third field: expected minimum
# occurrence count - fewer matches means the source drifted, so fail loud.
#
# Differences from the original spec table, verified against the fetched page:
#   * extra needles handle the Snowflake identifiers (RO/RW/WH role and
#     warehouse names) in the "Snowflake surface" section (outside every
#     block), which would otherwise trip the leftover scan; a fresh
#     instance's roles are born with its own name - nothing to rename.
NEEDLES = [
    ("THE_COCO_CREATOR_RO", "{{FORMAL_NAME}}_RO", 1),
    ("THE_COCO_CREATOR_RW", "{{FORMAL_NAME}}_RW", 1),
    ("github.com/ohallaatme/THE_COCO_CREATOR", "{{REPO_URL}}", 2),
    ("THE_COCO_CREATOR_WH", "{{FORMAL_NAME}}_WH", 1),
    ("THE_COCO_CREATOR", "{{FORMAL_NAME}}", 2),
    ("Geppetto", "{{ALIAS}}", 2),
    ("Pinocchio", "{{PERSONA_NAME}}", 2),
    # starfield rgba() prefixes track the dark accent / live colors
    ("rgba(192,168,232,", "{{ACCENT_DARK_RGBA}}", 1),
    ("rgba(89,224,255,", "{{LIVE_DARK_RGBA}}", 1),
    ("#C0A8E8", "{{ACCENT_DARK}}", 2),
    ("#82B4E8", "{{LINK_DARK}}", 2),
    # note: also rethemes light-mode --ice, which shares this hex by design
    ("#59E0FF", "{{LIVE_DARK}}", 4),
]

LEFTOVER_RE = re.compile(
    r"THE_COCO_CREATOR|THE_CREATOR|Geppetto|Pinocchio|THE_MASTER|ohallaatme",
    re.IGNORECASE)

# CSS classes the hand-authored lineage partial reuses.
REQUIRED_CSS_CLASSES = [
    ".xg", ".xg-lane", ".xg-label", ".xg-track", ".xg-par", ".xg-col",
    ".xg-col-h", ".xg-arrow", ".xg-hint", ".node", ".pend", ".inspector",
]

TOKEN_RE = re.compile(r"\{\{(BLOCK:[a-z0-9-]+|[A-Z_]+)\}\}")


def die(msg):
    print(f"make_template: error: {msg}", file=sys.stderr)
    sys.exit(1)


def block_markers(name):
    """Regexes for the start/end markers of a named block (HTML or JS form)."""
    start = re.compile(
        r"(?:<!--\s*tpl:block\s+%s\s*-->|/\*\s*tpl:block\s+%s\s*\*/)"
        % (re.escape(name), re.escape(name)))
    end = re.compile(
        r"(?:<!--\s*tpl:endblock\s+%s\s*-->|/\*\s*tpl:endblock(?:\s+%s)?\s*\*/)"
        % (re.escape(name), re.escape(name)))
    return start, end


def extract_blocks(html):
    """Replace each marked block (markers included) with {{BLOCK:name}}."""
    for name in BLOCKS:
        start_re, end_re = block_markers(name)
        starts = list(start_re.finditer(html))
        if not starts:
            die(f"marker not found: tpl:block {name}")
        if len(starts) > 1:
            die(f"duplicate marker: tpl:block {name} appears {len(starts)} times")
        start = starts[0]
        end = end_re.search(html, start.end())
        if not end:
            die(f"unbalanced marker: tpl:block {name} has no tpl:endblock")
        html = html[:start.start()] + "{{BLOCK:%s}}" % name + html[end.end():]
    stray = re.search(r"tpl:(?:end)?block[^\n]*", html)
    if stray:
        die(f"stray/unknown marker left after extraction: {stray.group(0)!r}")
    return html


def apply_needles(html):
    for needle, token, min_count in sorted(NEEDLES, key=lambda n: -len(n[0])):
        count = html.count(needle)
        if count == 0:
            die(f"needle not found in source (drift?): {needle!r}")
        if count < min_count:
            die(f"needle {needle!r}: found {count}, expected >= {min_count}")
        html = html.replace(needle, token)
    return html


def scan_leftovers(html):
    bad = []
    for i, line in enumerate(html.splitlines(), 1):
        for m in LEFTOVER_RE.finditer(line):
            bad.append((i, m.group(0), line.strip()[:100]))
    if bad:
        for lineno, word, ctx in bad:
            print(f"make_template: leftover {word!r} at line {lineno}: {ctx}",
                  file=sys.stderr)
        die(f"{len(bad)} leftover instance string(s) after substitution")


def check_css(source_html):
    style = "\n".join(re.findall(r"<style>(.*?)</style>", source_html, re.S))
    missing = [c for c in REQUIRED_CSS_CLASSES if c not in style]
    if missing:
        print("make_template: warning: lineage partial expects CSS classes "
              "missing from source: " + ", ".join(missing), file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", default=str(REPO_ROOT / "docs" / "index.html"))
    ap.add_argument("--out-template",
                    default=str(REPO_ROOT / "templates" / "dashboard.template.html"))
    ap.add_argument("--out-tokens",
                    default=str(REPO_ROOT / "templates" / "tokens.json"))
    args = ap.parse_args(argv)

    src_path = Path(args.source)
    if not src_path.is_file():
        die(f"source not found: {src_path}")
    source = src_path.read_text(encoding="utf-8")
    if "{{" in source:
        die("source already contains '{{' - refusing to tokenize twice")

    check_css(source)
    html = extract_blocks(source)
    html = apply_needles(html)
    scan_leftovers(html)

    # Record provenance right after the doctype.
    lines = html.split("\n")
    if lines and lines[0].lower().startswith("<!doctype"):
        lines.insert(1, HEADER_COMMENT)
    else:
        lines.insert(0, HEADER_COMMENT)
    html = "\n".join(lines)

    tokens = sorted(set(TOKEN_RE.findall(html)))
    simple = [t for t in tokens if not t.startswith("BLOCK:")]
    blocks = [t[len("BLOCK:"):] for t in tokens if t.startswith("BLOCK:")]
    if set(blocks) != set(BLOCKS):
        die(f"template block set {sorted(blocks)} != expected {sorted(BLOCKS)}")

    out_template = Path(args.out_template)
    out_tokens = Path(args.out_tokens)
    out_template.parent.mkdir(parents=True, exist_ok=True)
    out_tokens.parent.mkdir(parents=True, exist_ok=True)
    out_template.write_text(html, encoding="utf-8", newline="\n")
    payload = {
        "source": "docs/index.html",
        "snapshot": SNAPSHOT,
        "tokens": simple,
        "blocks": sorted(blocks),
    }
    out_tokens.write_text(json.dumps(payload, indent=2) + "\n",
                          encoding="utf-8", newline="\n")
    print(f"wrote {out_template} ({len(html)} chars, "
          f"{len(simple)} tokens + {len(blocks)} blocks) and {out_tokens}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
