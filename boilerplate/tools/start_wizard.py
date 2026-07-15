#!/usr/bin/env python3
"""Start wizard: scaffold a NEW framework instance with a themed dashboard.

Collects instance info (prompting interactively for anything not supplied as
a flag), calls scaffold.sh / scaffold.ps1, then layers on top of the scaffold:

  1. a filled persona/PERSONA.md (H1 = persona name, section skeleton;
     an optional '## Theme Song' section appears only when --theme-song is
     given - literal value, or a pending-search marker for "search");
  2. an IDENTITY.md instance block (formal name + quoted alias);
  3. docs/index.html rendered from templates/dashboard.template.html with a
     planned-DAG lineage graph seeded from the instance's research task;
  4. KICKOFF_PROMPT.md rendered from templates/KICKOFF_PROMPT.template.md —
     the instance's first-message prompt (identity, mission + scope, first
     task, model guidance). --scope / --scope-file supply the decided
     architecture; --first-task overrides the default Phase 0 bring-up line.

stdlib only; no repo-package imports. Fully non-interactive when every prompt
has a flag (or with --yes). If stdin is not a TTY and a required value is
missing, exits 2 naming the flag.

Usage: ./start.sh <target-dir> [flags]   (see --help for the flag list)
"""
import argparse
import datetime
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = REPO_ROOT / "templates" / "dashboard.template.html"
TOKENS_PATH = REPO_ROOT / "templates" / "tokens.json"
LINEAGE_PARTIAL = REPO_ROOT / "templates" / "partials" / "lineage_planned.html"
LINEAGE_DATA_PARTIAL = REPO_ROOT / "templates" / "partials" / "lineage_planned_data.js"
KICKOFF_TEMPLATE_PATH = REPO_ROOT / "templates" / "KICKOFF_PROMPT.template.md"

NAME_RE = re.compile(r"^THE_[A-Z0-9]+(_[A-Z0-9]+)*$")
ALIAS_RE = re.compile(r"^[A-Za-z][A-Za-z0-9-]*$")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")

THEME_SONG_MARKER = "THEME_SONG:PENDING_SEARCH"

# Curated Y2K palettes; every hex is drawn from the dashboard's existing skin.
# lilac is the Geppetto default. link/live stay on the glacier-blue /
# Blue-Fairy-cyan defaults unless a palette deliberately moves them.
PALETTES = {
    "lilac": {"accent_dark": "#C0A8E8", "accent_light": "#8F6FC9",
              "link_dark": "#82B4E8", "link_light": "#3D7BC4",
              "live_dark": "#59E0FF", "live_light": "#1FA8C9"},
    "tangerine": {"accent_dark": "#FFA05C", "accent_light": "#D96F2E",
                  "link_dark": "#82B4E8", "link_light": "#3D7BC4",
                  "live_dark": "#59E0FF", "live_light": "#1FA8C9"},
    "glacier": {"accent_dark": "#9CCBF0", "accent_light": "#4F86C6",
                "link_dark": "#82B4E8", "link_light": "#3D7BC4",
                "live_dark": "#59E0FF", "live_light": "#1FA8C9"},
    "emerald": {"accent_dark": "#64D98A", "accent_light": "#2E9E5B",
                "link_dark": "#82B4E8", "link_light": "#3D7BC4",
                "live_dark": "#59E0FF", "live_light": "#1FA8C9"},
}

TASK_SHORT_LEN = 60

# Kickoff prompt: default first task (Phase 0 of docs/BUILD_PLAN.md - still
# the right opening move for any fresh instance) and the scope used when the
# user has no decided-upon architecture yet.
DEFAULT_FIRST_TASK = ("Phase 0 bring-up: verify evals, wire Snowflake SQL "
                      "tools, exercise the HITL gate flow, tune gate policy")
DEFAULT_SCOPE = ("no architecture is pre-decided. Derive the technical "
                 "scope from the mission and docs/BUILD_PLAN.md; propose "
                 "architecture choices to the owner before acting on them.")

# Project type -> what the human launches. "coding" is the framework
# default: ONE AI-coding-assistant terminal; Coco (Cortex Code) joins
# interactively only when a task needs live Snowflake expertise. Commands
# are identical on macOS and Windows (the assistant CLI / `cortex` on PATH;
# per-runtime wiring in docs/RUNTIMES.md). Only the files relevant to the
# chosen runtimes are placed in the target (e.g. .cursorrules is pruned
# from a coco-only instance).
PROJECT_TYPES = {
    "coding": (
        "One terminal is the framework default. cd into this instance and "
        "open your AI coding assistant (`cursor`, `claude`, ... — wiring in "
        "docs/RUNTIMES.md), then paste this file as the first message. Open "
        "a second, interactive Cortex Code terminal (`cortex`, \"Coco\") in "
        "this same directory ONLY when a task needs live Snowflake "
        "expertise (see MODEL GUIDANCE); the two collaborate via A2A "
        "envelopes in .cortex/state/messages/."),
    "coco": (
        "One terminal: cd into this instance and launch Cortex Code "
        "(`cortex`) — \"Coco\" is the primary agent for this Snowflake "
        "project. Paste this file there as the first message."),
    "combined": (
        "Two terminals, BOTH in this instance's directory: (1) your AI "
        "coding assistant (`cursor`, `claude`, ...) — coding + "
        "orchestration; paste this file THERE. (2) an interactive Cortex "
        "Code session (`cortex`, \"Coco\") — the Snowflake data expert. "
        "They collaborate via A2A envelopes in .cortex/state/messages/ "
        "(keep Coco interactive: headless `cortex exec` is unavailable on "
        "some subscription tiers; see docs/A2A-PROTOCOL.md)."),
}
DEFAULT_PROJECT_TYPE = "coding"
# accepted spelling from the pre-rename era; normalized to "coco"
PROJECT_TYPE_ALIASES = {"snowflake": "coco"}
# files that only make sense when a coding assistant is in the loop
CODING_RUNTIME_FILES = (".cursorrules",)

# The kickoff template's token set is small and separate from the dashboard's
# templates/tokens.json (which tools/make_template.py owns); it is asserted
# here with the same fail-loud discipline.
KICKOFF_TOKENS = {"FORMAL_NAME", "ALIAS", "PERSONA_NAME",
                  "TASK", "SCOPE", "FIRST_TASK", "LAUNCH"}
KICKOFF_TOKEN_RE = re.compile(r"\{\{([A-Z_]+)\}\}")


# ---------------------------------------------------------------- utilities

def fail(msg, code=2):
    print(f"start_wizard: error: {msg}", file=sys.stderr)
    sys.exit(code)


def color(s, code):
    if sys.stdout.isatty():
        return f"\033[{code}m{s}\033[0m"
    return s


def html_escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def js_escape(s):
    return (s.replace("\\", "\\\\").replace('"', '\\"')
             .replace("<", "\\u003c").replace("\n", " "))


def hex_to_rgba_prefix(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r},{g},{b},"


def strip_leading_comment(text, kind):
    """Drop a partial file's leading doc comment so it never ships."""
    if kind == "html":
        return re.sub(r"^\s*<!--.*?-->\s*", "", text, count=1, flags=re.S)
    return re.sub(r"^\s*/\*.*?\*/\s*", "", text, count=1, flags=re.S)


def task_short(task):
    t = " ".join(task.split())
    if len(t) > TASK_SHORT_LEN:
        t = t[:TASK_SHORT_LEN].rstrip() + "…"
    return t


def normalize_repo(repo):
    r = repo.strip().rstrip("/")
    r = re.sub(r"^https?://", "", r)
    if r.endswith(".git"):
        r = r[:-4]
    return r


# ------------------------------------------------------------- validation

def valid_name(v):
    if not NAME_RE.match(v):
        return ("must be SCREAMING_SNAKE_CASE starting with THE_ "
                "(e.g. THE_SCHOLAR), matching ^THE_[A-Z0-9]+(_[A-Z0-9]+)*$")
    return None


def valid_alias(v):
    if not ALIAS_RE.match(v):
        return ("must be a single word starting with a letter "
                "(letters, digits, hyphens only), e.g. Newton")
    return None


def valid_nonempty(v):
    if not v.strip():
        return "must not be empty"
    return None


def valid_accent(v):
    if not HEX_RE.match(v):
        return "must be a #RRGGBB hex color, e.g. #FFA05C"
    return None


# ------------------------------------------------------------- prompting

def collect(args, flag, prompt, validator, default=None):
    """Resolve one value: flag > default(with --yes) > interactive prompt."""
    value = getattr(args, flag.lstrip("-").replace("-", "_"))
    if value is not None:
        err = validator(value)
        if err:
            fail(f"--{flag.lstrip('-')} {err} (got: {value!r})")
        return value
    if args.yes or not sys.stdin.isatty():
        if default is not None:
            return default
        fail(f"missing required flag --{flag.lstrip('-')} "
             f"(stdin is not a TTY / --yes given, cannot prompt)")
    while True:
        suffix = f" [{default}]" if default is not None else ""
        try:
            raw = input(f"{prompt}{suffix}: ").strip()
        except EOFError:
            fail(f"missing required flag --{flag.lstrip('-')} (stdin closed)")
        if not raw and default is not None:
            return default
        err = validator(raw)
        if err is None:
            return raw
        print(f"  invalid: {err}", file=sys.stderr)


# ------------------------------------------------------------- scaffold

def run_scaffold(target, force, git):
    if platform.system() == "Windows":
        cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
               "-File", str(REPO_ROOT / "scaffold.ps1"), str(target)]
        if force:
            cmd.append("-Force")
        if git:
            cmd.append("-Git")
    else:
        cmd = ["bash", str(REPO_ROOT / "scaffold.sh"), str(target)]
        if force:
            cmd.append("--force")
        if git:
            cmd.append("--git")
    sys.stdout.flush()
    res = subprocess.run(cmd, stdin=subprocess.DEVNULL)
    if res.returncode != 0:
        fail(f"scaffold failed (exit {res.returncode}); "
             "use --force to overwrite an existing instance",
             code=res.returncode or 1)


# --------------------------------------------------------- content writers

def persona_md(cfg):
    today = datetime.date.today().isoformat()
    if cfg["theme_song"] is None:
        # Theme song is strictly opt-in: omitted flag / blank prompt means
        # no '## Theme Song' section, no marker, and a silent hook.
        theme = ""
    elif cfg["theme_song"].strip().lower() == "search":
        theme = f"""## Theme Song

<!-- {THEME_SONG_MARKER} -->

Status: pending &mdash; search requested at scaffold time ({today}).

First-session instructions (surfaced by the session-start hook until done):

1. Web-search 2&ndash;3 candidate songs that fit the persona archetype
   described above; propose them to the owner with a one-line rationale each.
2. On the owner's pick, replace this section's body with a single line:
   `Theme song: <Artist — Title>`
3. Delete the `{THEME_SONG_MARKER}` comment above so the session-start
   reminder self-clears. Never invent or assert a theme song without the
   owner's pick.
"""
    else:
        theme = f"""## Theme Song

Theme song: {cfg["theme_song"]}
"""
    doc = f"""# {cfg["persona_name"]}

{cfg["persona_desc"]}

The persona archetype of {cfg["name"]} ("{cfg["alias"]}"). The persona guides
design; agents never roleplay it at users. See IDENTITY.md for the naming
standard.

## Archetypal Roles

### <Role 1>

<Describe the first archetypal role and the arc it traces.>

### <Role 2>

<Describe the second archetypal role.>

## Operational Mapping

Each story beat maps to a real mechanism in this framework:

| Story beat | Framework mechanism |
|---|---|
| <beat> | <mechanism> |

## Design Standards

- The persona guides design; agents never roleplay it at users. It shapes
  what mechanisms exist and why, not the voice of any response.
- Caution: over-anthropomorphization creates user over-trust risk. The
  persona is an internal design compass, not a claim about the system's
  nature or reliability.

{theme}"""
    return doc.rstrip("\n") + "\n"


def agent_md(cfg):
    """Instance-branded AGENT.md — the canonical entry point every runtime
    loads first (per-runtime wiring: docs/RUNTIMES.md).

    Overwrites the scaffold's neutral copy so a new session's very first
    identity signal names THIS instance, never the framework it came from
    (lineage lives in docs/GUIDE.md; no branding words here so the
    branding-leak scan can cover this file).
    """
    return f"""# {cfg["name"]} ("{cfg["alias"]}") — agent entry point
This project is {cfg["name"]} ("{cfg["alias"]}"). YOU are {cfg["name"]} —
persona archetype {cfg["persona_name"]}. IDENTITY.md and persona/PERSONA.md
define who you are; KICKOFF_PROMPT.md defines the mission. You are an
instance of a reusable agentic framework — you are NOT the framework, and
never adopt another project's name. Read AGENTS.md for the ground rules
(they apply verbatim here). Key paths: docs/GUIDE.md (full explanation),
docs/PATTERNS.md (topology selection — run pattern-select before any
multi-step task), docs/BUILD_PLAN.md (what to build next), .cortex/state/
(durable state), context_manager/ (algorithm package). All HITL gates,
concurrency rules, and A2A envelope conventions in docs/ apply identically
in every agent runtime (per-runtime wiring: docs/RUNTIMES.md).

PLANNING STANDARD — applies in EVERY planning surface, including your
runtime's native plan mode: a multi-step plan is incomplete unless it
follows .cortex/skills/pattern-select/SKILL.md and
.cortex/skills/team-brief/SKILL.md — the six-feature score table WITH a
calculation column, the decision-tree walk in full sentences, and the
execution DAG (directed acyclic graph: agents, branches, write sets,
models; human gates visually distinct) written durably to
.cortex/state/EXECUTION_PLAN.md — presented for owner approval before any
work executes.
"""


def identity_md(cfg):
    return f"""# Identity — naming standard

Every instance of this framework carries a two-part identity:

1. **Formal name** — `THE_<NAME>` in SCREAMING_SNAKE_CASE. This is the
   README title (H1), the name used in docs, and the prefix for any
   instance-scoped resources.
2. **Common-name alias** — exactly one single-word name, always written in
   double quotes in prose (e.g. "{cfg["alias"]}"). This is the **repository
   name** (unquoted there, since Git hosting disallows quotes) and the name
   used in conversation where the formal name would be heavy.

## This instance

| Field | Value |
|---|---|
| Formal name (README title) | {cfg["name"]} |
| Alias (repository name) | "{cfg["alias"]}" — {cfg["repo"]} |
| Persona archetype | `persona/PERSONA.md` |

## Spawned frameworks

Any framework scaffolded from this one must adopt the same pair convention:
a `THE_<NAME>` formal name as its README title plus exactly one quoted
single-word alias as its repository name, recorded in its own root
`IDENTITY.md`.

The persona archetype (the design-guiding character for the instance) does
not live here — it lives in `persona/PERSONA.md`. See that file for the
standards on how personas are used (design guide, never user-facing roleplay).
"""


def about_intro_block(cfg):
    f, a = html_escape(cfg["name"]), html_escape(cfg["alias"])
    task = html_escape(cfg["task"].strip())
    return f"""<p style="max-width:72ch;font-size:14px;margin:0 0 10px">
<strong>{f} &ldquo;{a}&rdquo;</strong> is a freshly scaffolded instance of a reusable
agentic-framework template: a <strong>governed multi-agent system</strong> with one standing
research mission &mdash; <strong>{task}</strong>. Nothing in it is a running service: it is
conventions (who writes which file), specifications (what an agent definition and a returned
summary must contain), policies (which actions need a human), and algorithms (how the context
window is filled, emptied, and remembered) &mdash; with the agent runtime supplying the model
loop, tools, and subagent spawning. Everything follows from one fact: <em>sessions do not
persist and context windows are finite</em>, so files are the only durable memory, summaries
are the only channel between agents, and every token is a spending decision.</p>"""


def readout_block(cfg, n_stages):
    a = html_escape(cfg["alias"].upper())
    return f"""<section>
<h2>{a}/OS &middot; readout &middot; planned</h2>
<div class="summary">
  <div class="stat"><div class="n">0/{n_stages}</div><div class="l">planned stages complete</div></div>
  <div class="stat"><div class="n">8</div><div class="l">flow topologies</div></div>
  <div class="stat"><div class="n">3</div><div class="l">protocols: MCP &middot; A2A &middot; ACP</div></div>
  <div class="stat"><div class="n">green</div><div class="l">evals at scaffold time</div></div>
</div>
</section>"""


def persona_panel_block(cfg):
    p = html_escape(cfg["persona_name"])
    desc = html_escape(cfg["persona_desc"].strip())
    return f"""<section class="panel">
<h2>Persona &mdash; anthropomorphic design, operationalized</h2>
<p style="max-width:68ch;font-size:14px;margin:0 0 14px">
&ldquo;{p}&rdquo; &mdash; {desc} The persona guides <em>design</em>; agents never roleplay
it at users. Fill the operational mapping below as mechanisms are chosen: each story beat
should name something the framework actually enforces (see <code>persona/PERSONA.md</code>).
</p>
<div class="persona-grid">
  <div class="prow head"><div class="a">Archetype beat</div><div>Framework mechanism</div></div>
  <div class="prow"><div class="a">&lt;beat&gt;</div><div>&lt;mechanism&gt; &mdash; to be mapped in <code>persona/PERSONA.md</code></div></div>
  <div class="prow"><div class="a">&lt;beat&gt;</div><div>&lt;mechanism&gt;</div></div>
</div>
</section>"""


DATA_K_RE = re.compile(r'data-k="([^"]+)"')
D_KEY_RE = re.compile(r'^\s*"([A-Za-z0-9_-]+)":\[', re.M)
ORCH_LANE_RE = re.compile(
    r'Orchestrator.*?<div class="xg-track">(.*?)</div></div>', re.S)


def render_lineage(cfg):
    """Fill the lineage partials; assert data-k keys == D keys."""
    html = strip_leading_comment(
        LINEAGE_PARTIAL.read_text(encoding="utf-8"), "html")
    data = strip_leading_comment(
        LINEAGE_DATA_PARTIAL.read_text(encoding="utf-8"), "js")
    short = task_short(cfg["task"])
    html = (html.replace("{{ALIAS}}", html_escape(cfg["alias"]))
                .replace("{{TASK_SHORT}}", html_escape(short)))
    data = data.replace("{{TASK_SHORT}}", js_escape(short))

    node_keys = set(DATA_K_RE.findall(html))
    d_keys = set(D_KEY_RE.findall(data))
    if node_keys != d_keys:
        fail("lineage partial drift: data-k keys != D keys "
             f"(only in partial: {sorted(node_keys - d_keys)}, "
             f"only in data.js: {sorted(d_keys - node_keys)})", code=1)

    lane = ORCH_LANE_RE.search(html)
    n_stages = len(DATA_K_RE.findall(lane.group(1))) if lane else 7
    return html, data, n_stages


def render_dashboard(cfg):
    if not TEMPLATE_PATH.is_file() or not TOKENS_PATH.is_file():
        fail(f"missing template files under {TEMPLATE_PATH.parent} "
             "(run: python3 tools/make_template.py)", code=1)
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    meta = json.loads(TOKENS_PATH.read_text(encoding="utf-8"))
    expected = set(meta["tokens"]) | {"BLOCK:" + b for b in meta["blocks"]}

    lineage_html, lineage_data, n_stages = render_lineage(cfg)
    pal = cfg["palette_colors"]
    fills = {
        "FORMAL_NAME": html_escape(cfg["name"]),
        "ALIAS": html_escape(cfg["alias"]),
        "PERSONA_NAME": html_escape(cfg["persona_name"]),
        "REPO_URL": html_escape(cfg["repo"]),
        "ACCENT_DARK": pal["accent_dark"],
        "LINK_DARK": pal["link_dark"],
        "LIVE_DARK": pal["live_dark"],
        "ACCENT_DARK_RGBA": hex_to_rgba_prefix(pal["accent_dark"]),
        "LIVE_DARK_RGBA": hex_to_rgba_prefix(pal["live_dark"]),
        "BLOCK:about-intro": about_intro_block(cfg),
        "BLOCK:readout": readout_block(cfg, n_stages),
        "BLOCK:lineage": lineage_html,
        "BLOCK:lineage-data": lineage_data,
        "BLOCK:persona-panel": persona_panel_block(cfg),
    }
    if set(fills) != expected:
        fail("wizard fill-set does not match templates/tokens.json "
             f"(missing: {sorted(expected - set(fills))}, "
             f"extra: {sorted(set(fills) - expected)}) - regenerate the "
             "template or update the wizard", code=1)

    page = template
    for key in sorted(fills, key=lambda k: (not k.startswith("BLOCK:"), k)):
        page = page.replace("{{%s}}" % key, fills[key])
    if "{{" in page:
        line = next((i for i, l in enumerate(page.splitlines(), 1) if "{{" in l), "?")
        fail(f"unfilled token remains in rendered dashboard (line {line})", code=1)
    return page


def render_kickoff(cfg):
    """Fill templates/KICKOFF_PROMPT.template.md; fail loud on token drift."""
    if not KICKOFF_TEMPLATE_PATH.is_file():
        fail(f"missing kickoff template {KICKOFF_TEMPLATE_PATH}", code=1)
    template = KICKOFF_TEMPLATE_PATH.read_text(encoding="utf-8")
    found = set(KICKOFF_TOKEN_RE.findall(template))
    if found != KICKOFF_TOKENS:
        fail("kickoff template drift: template tokens != wizard fill set "
             f"(missing from template: {sorted(KICKOFF_TOKENS - found)}, "
             f"unknown in template: {sorted(found - KICKOFF_TOKENS)})", code=1)
    fills = {
        "FORMAL_NAME": cfg["name"],
        "ALIAS": cfg["alias"],
        "PERSONA_NAME": cfg["persona_name"],
        "TASK": " ".join(cfg["task"].split()),
        "SCOPE": cfg["scope"].strip(),
        "FIRST_TASK": " ".join(cfg["first_task"].split()),
        "LAUNCH": PROJECT_TYPES[cfg["project_type"]],
    }
    page = template
    for key, val in fills.items():
        page = page.replace("{{%s}}" % key, val)
    leftover = sorted(set(KICKOFF_TOKEN_RE.findall(page)) & KICKOFF_TOKENS)
    if leftover:
        fail(f"unfilled token remains in rendered kickoff: {leftover}", code=1)
    return page


# ------------------------------------------------------------------ main

def build_parser():
    ap = argparse.ArgumentParser(
        prog="start.sh",
        description="Scaffold a new framework instance with a themed dashboard.")
    ap.add_argument("target", help="target directory for the new instance")
    ap.add_argument("--name", help="formal name, e.g. THE_SCHOLAR")
    ap.add_argument("--alias", help='single-word alias, e.g. Newton')
    ap.add_argument("--persona-name", dest="persona_name",
                    help="persona archetype name, e.g. Ada")
    ap.add_argument("--persona-desc", dest="persona_desc",
                    help="one-paragraph persona description")
    ap.add_argument("--task",
                    help="the research task this framework performs (free text)")
    ap.add_argument("--project-type", dest="project_type",
                    choices=sorted(PROJECT_TYPES) + sorted(PROJECT_TYPE_ALIASES),
                    help="what kind of instance this is: coding (one AI "
                         "coding assistant - the default), coco (Cortex Code "
                         '"Coco" only; "snowflake" is an accepted alias), or '
                         "combined (coding agent + Coco via A2A); drives the "
                         "LAUNCH guidance in KICKOFF_PROMPT.md and which "
                         "runtime files are placed")
    theme = ap.add_mutually_exclusive_group()
    theme.add_argument("--palette", choices=sorted(PALETTES),
                       help="curated color palette (default: lilac)")
    theme.add_argument("--accent",
                       help="#RRGGBB accent for both modes (keeps link/live defaults)")
    ap.add_argument("--theme-song", dest="theme_song",
                    help='optional: "Artist — Title" (or "Artist - Title"), '
                         'or the sentinel "search" to have the first session '
                         'search and propose candidates; omit for no theme '
                         'song at all')
    ap.add_argument("--repo", help="repository URL (default: the alias as a placeholder)")
    scope = ap.add_mutually_exclusive_group()
    scope.add_argument("--scope",
                       help="decided-upon architecture / technical scope of "
                            "work for the kickoff prompt (free text; omit "
                            "for the derive-it-yourself default)")
    scope.add_argument("--scope-file", dest="scope_file",
                       help="path to a file whose content becomes the "
                            "kickoff scope (e.g. an ARCHITECTURE.md from an "
                            "existing repo)")
    ap.add_argument("--first-task", dest="first_task",
                    help="first task the kickoff prompt runs through "
                         f'/pattern-select (default: "{DEFAULT_FIRST_TASK}")')
    ap.add_argument("--force", action="store_true",
                    help="overwrite an existing instance in the target")
    ap.add_argument("--git", action="store_true",
                    help="git init the target if it is not already a repo")
    ap.add_argument("--yes", action="store_true",
                    help="accept defaults and never prompt")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.accent is not None:
        err = valid_accent(args.accent)
        if err:
            fail(f"--accent {err} (got: {args.accent!r})")

    cfg = {}
    cfg["name"] = collect(args, "name", "Formal name (THE_<NAME>)", valid_name)
    cfg["alias"] = collect(args, "alias", "Single-word alias", valid_alias)
    cfg["persona_name"] = collect(args, "persona-name", "Persona name",
                                  valid_nonempty)
    cfg["persona_desc"] = collect(args, "persona-desc",
                                  "Persona description (one paragraph)",
                                  valid_nonempty)
    cfg["task"] = collect(args, "task",
                          "Research task this framework performs",
                          valid_nonempty)
    cfg["project_type"] = collect(
        args, "project-type",
        'Project type (coding = your AI coding assistant / coco = Cortex '
        'Code "Coco" only / combined = coding agent + Coco via A2A)',
        lambda v: None if v in PROJECT_TYPES or v in PROJECT_TYPE_ALIASES
        else f"must be one of: {', '.join(sorted(PROJECT_TYPES))}",
        default=DEFAULT_PROJECT_TYPE)
    cfg["project_type"] = PROJECT_TYPE_ALIASES.get(cfg["project_type"],
                                                   cfg["project_type"])
    if args.accent:
        pal = dict(PALETTES["lilac"])
        pal["accent_dark"] = args.accent.upper()
        pal["accent_light"] = args.accent.upper()
        cfg["palette"] = f"custom accent {args.accent.upper()}"
    else:
        name = collect(args, "palette",
                       f"Palette ({'/'.join(sorted(PALETTES))})",
                       lambda v: None if v in PALETTES else
                       f"must be one of: {', '.join(sorted(PALETTES))}",
                       default="lilac")
        pal = PALETTES[name]
        cfg["palette"] = name
    cfg["palette_colors"] = pal
    # Theme song is strictly opt-in: omitted flag (non-interactive/--yes) or
    # a blank interactive answer means no theme song at all - no section, no
    # pending marker, silent hook. "search" must be requested explicitly.
    if args.theme_song is not None:
        err = valid_nonempty(args.theme_song)
        if err:
            fail(f"--theme-song {err} (omit the flag to skip the theme song)")
        cfg["theme_song"] = args.theme_song
    elif args.yes or not sys.stdin.isatty():
        cfg["theme_song"] = None
    else:
        try:
            raw = input('Theme song ("Artist — Title", "search", or Enter '
                        'to skip): ').strip()
        except EOFError:
            raw = ""
        cfg["theme_song"] = raw or None
    cfg["repo"] = normalize_repo(
        collect(args, "repo", "Repository URL", valid_nonempty,
                default=args.alias or cfg["alias"]))
    # Scope is optional free text (--scope XOR --scope-file; argparse enforces
    # the exclusivity). Omitted / blank interactive answer -> DEFAULT_SCOPE.
    if args.scope_file is not None:
        scope_path = Path(args.scope_file).expanduser()
        if not scope_path.is_file():
            fail(f"--scope-file: no such file: {scope_path}")
        content = scope_path.read_text(encoding="utf-8").strip()
        if not content:
            fail(f"--scope-file: file is empty: {scope_path}")
        cfg["scope"] = content
    elif args.scope is not None:
        err = valid_nonempty(args.scope)
        if err:
            fail(f"--scope {err} (omit the flag for the default scope)")
        cfg["scope"] = args.scope
    elif args.yes or not sys.stdin.isatty():
        cfg["scope"] = DEFAULT_SCOPE
    else:
        try:
            raw = input("Scope / decided architecture (free text, Enter "
                        "to skip): ").strip()
        except EOFError:
            raw = ""
        cfg["scope"] = raw or DEFAULT_SCOPE
    cfg["first_task"] = collect(args, "first-task",
                                "First task (for /pattern-select)",
                                valid_nonempty, default=DEFAULT_FIRST_TASK)

    target = Path(args.target).expanduser()

    # Summary + confirmation (interactive runs only).
    if cfg["theme_song"] is None:
        theme_disp = "(none - skipped)"
    elif cfg["theme_song"].strip().lower() == "search":
        theme_disp = "pending - first session searches & proposes"
    else:
        theme_disp = cfg["theme_song"]
    rows = [("Target", str(target)), ("Formal name", cfg["name"]),
            ("Alias", f'"{cfg["alias"]}"'), ("Persona", cfg["persona_name"]),
            ("Persona desc", cfg["persona_desc"][:70]),
            ("Research task", cfg["task"][:70]),
            ("Project type", cfg["project_type"]),
            ("Scope", cfg["scope"][:70]),
            ("First task", cfg["first_task"][:70]),
            ("Palette", cfg["palette"]),
            ("Theme song", theme_disp), ("Repo", cfg["repo"]),
            ("Force", str(args.force)), ("Git init", str(args.git))]
    width = max(len(k) for k, _ in rows)
    print(color("New framework instance:", "1"))
    for k, v in rows:
        print(f"  {k.ljust(width)}  {v}")
    if not args.yes and sys.stdin.isatty():
        try:
            ok = input("Proceed? [y/N]: ").strip().lower()
        except EOFError:
            ok = ""
        if ok not in ("y", "yes"):
            print("aborted.")
            return 1

    # 1. scaffold (never reimplemented here)
    run_scaffold(target, args.force, args.git)

    # 2. persona (overwrites the scaffold's placeholder)
    persona_path = target / "persona" / "PERSONA.md"
    persona_path.parent.mkdir(parents=True, exist_ok=True)
    persona_path.write_text(persona_md(cfg), encoding="utf-8", newline="\n")

    # 3. identity instance block + instance-branded AGENT.md (overwrites
    # the scaffold's neutral copy; AGENT.md is the entry point every runtime
    # loads first, so it must name THIS instance, not the framework it came
    # from)
    (target / "IDENTITY.md").write_text(identity_md(cfg),
                                        encoding="utf-8", newline="\n")
    (target / "AGENT.md").write_text(agent_md(cfg),
                                     encoding="utf-8", newline="\n")

    # 4. themed dashboard
    page = render_dashboard(cfg)
    docs = target / "docs"
    docs.mkdir(parents=True, exist_ok=True)
    (docs / "index.html").write_text(page, encoding="utf-8", newline="\n")

    # 5. kickoff prompt (the instance's first message; scaffold no longer
    # ships a copy - this render is the only source)
    (target / "KICKOFF_PROMPT.md").write_text(render_kickoff(cfg),
                                              encoding="utf-8", newline="\n")

    # 6. runtime-relevant files only: a coco-only instance has no coding
    # assistant in the loop, so the coding-runtime adapters are pruned
    pruned = []
    if cfg["project_type"] == "coco":
        for rel in CODING_RUNTIME_FILES:
            p = target / rel
            if p.exists():
                p.unlink()
                pruned.append(rel)

    print()
    print(color(f"Instance {cfg['name']} \"{cfg['alias']}\" ready at: {target}", "1;32"))
    print(f"  persona/PERSONA.md   persona '{cfg['persona_name']}'"
          + ("  (theme song pending - first session proposes candidates)"
             if THEME_SONG_MARKER in persona_md(cfg) else ""))
    print("  IDENTITY.md          formal name + alias recorded")
    print(f"  AGENT.md             instance-branded entry point "
          f"(loaded first by any runtime: you are {cfg['name']})")
    print("  docs/index.html      themed dashboard with the planned build graph")
    print("  KICKOFF_PROMPT.md    identity, mission + scope, first task, "
          "model guidance")
    if pruned:
        print(f"  (pruned for coco-only: {', '.join(pruned)})")
    else:
        print("  .cursorrules         Cursor pre-wired; other runtimes: "
              "docs/RUNTIMES.md")
    launch_next = {
        "coding": ("open your AI coding assistant (`cursor`, `claude`, ... "
                   "- wiring in docs/RUNTIMES.md)"),
        "coco": 'open Cortex Code (`cortex`, "Coco")',
        "combined": ("open TWO terminals - your AI coding assistant and an "
                     'interactive Cortex Code session (`cortex`, "Coco")'),
    }[cfg["project_type"]]
    where = (" into the coding-assistant terminal"
             if cfg["project_type"] == "combined" else "")
    print(f"Next: cd into the target, {launch_next}, and paste "
          f"KICKOFF_PROMPT.md as your first message{where}. "
          "(Same commands on macOS and Windows.)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
