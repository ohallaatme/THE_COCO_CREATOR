# "Geppetto" &mdash; THE_COCO_CREATOR

**"Geppetto"** &#10022; &mdash; an open, runtime-agnostic agentic **multi-agent framework**: plug-and-play with
any AI coding assistant (Cursor, Claude Code, &hellip;) and Snowflake Cortex Code ("Coco"). This deployment
is **THE_COCO_CREATOR**, the open-source standard edition. Like its namesake, the framework is a
storyteller's workshop: you describe a character, and it carves a persona-driven agent team and brings
it to life.
Persona: [**Pinocchio**](persona/PERSONA.md) &middot; naming standard: [IDENTITY.md](IDENTITY.md) &middot; license: [Apache-2.0](LICENSE)

### &#9654; [Interactive dashboard &mdash; docs/index.html](docs/index.html)

[!["Geppetto" framework dashboard](docs/preview.png)](docs/index.html)

**New here? This README gets you running.** For the technical deep-dive &mdash; the drill-in lineage
graph, the example run with its concurrency breakouts, twenty clickable algorithm diagrams with real
code excerpts, the component tables, and the glossary &mdash; open the
**[interactive dashboard &rarr;](docs/index.html)** (self-contained, no build step; publishes cleanly to
GitHub Pages once this repo is public). GitHub strips CSS/JS from READMEs, so the interactivity lives
on the page.

## What you're setting up

A reusable scaffold that turns your AI coding assistant or Cortex Code from a single assistant into a **governed
multi-agent system** &mdash; conventions (who writes which file), specifications (what an agent definition
and a returned summary must contain), policies (which actions need a human), and algorithms (how the
context window is filled, emptied, and remembered). Nothing here is a running service, and it is
**text-and-SQL-first, not yet multimodal**. Every universal component ships in the box &mdash; role
definitions, eight flow topologies with scored selection, HITL (human-in-the-loop) gates, A2A
(agent-to-agent) mailboxes, context/memory management, evals, packaging &mdash; so a custom pipeline is a
composition choice, not an engineering project. The same files, gates, and protocols work identically
in every agent runtime (wiring per runtime: [docs/RUNTIMES.md](docs/RUNTIMES.md)).

Getting started is three steps: **(1)** answer the wizard's questions so the framework knows what you're
building, **(2)** run the setup commands, and **(3)** use the feedback loop and ad-hoc features as you go.

## Prerequisites

- **Python 3.10+** and **`git`**.
- **An AI coding assistant** (e.g. Cursor or Claude Code) or **Cortex Code** ("Coco") &mdash; the runtime that supplies the model loop.
- Snowflake credentials are needed **only** once you use the SQL tools (see Step 3), not to get started.

## Step 1 &mdash; Tell the framework what you're building

Clone the repo, then run the guided wizard. It asks a short series of questions and generates a complete
instance: its persona, identity, its own themed dashboard, and a `KICKOFF_PROMPT.md`.

```bash
git clone https://github.com/ohallaatme/THE_COCO_CREATOR.git && cd THE_COCO_CREATOR
./start.sh /path/to/my-project --git      # launches the interactive wizard
```

The wizard asks the following. Every **required** value can also be passed as a flag (handy for
scripting); **optional** values fall back to the listed default.

| Question | Flag | Required? | Rule / default |
|---|---|---|---|
| Formal name | `--name` | **required** | `THE_<NAME>` in SCREAMING_SNAKE_CASE, e.g. `THE_SCHOLAR` |
| Single-word alias | `--alias` | **required** | one word starting with a letter, e.g. `Newton` |
| Persona name | `--persona-name` | **required** | any non-empty text, e.g. `Ada` |
| Persona description | `--persona-desc` | **required** | one paragraph |
| Research task (the mission) | `--task` | **required** | free text |
| Project type | `--project-type` | optional | `coding` (default) &middot; `coco` &middot; `combined` &mdash; sets which terminal(s) to launch and which runtime files are placed |
| Color palette | `--palette` | optional | `lilac` (default) &middot; `emerald` &middot; `glacier` &middot; `tangerine` |
| Custom accent (instead of a palette) | `--accent` | optional | a `#RRGGBB` hex; **mutually exclusive with `--palette`** |
| Theme song | `--theme-song` | optional | **strictly opt-in** &mdash; omit to skip entirely |
| Repository URL | `--repo` | optional | defaults to the alias |
| Scope / decided architecture | `--scope` **or** `--scope-file` | optional | free text or a file path; **the two are mutually exclusive** |
| First task (for `/pattern-select`) | `--first-task` | optional | defaults to a Phase 0 bring-up task |

Pass `--yes` to accept every default and never prompt (fully non-interactive when the required values are
supplied as flags). Point the wizard at an existing codebase with `--scope`/`--scope-file` so it derives
the architecture instead of reinventing it.

> **The persona and its visual theme are researched *after* scaffolding, not typed blind here.** You give
> the wizard a name and a one-line description; the **first agent session** (Step 2) researches the
> persona archetype, proposes the instance's icon theme, and **stops for your approval in the terminal**
> before writing anything. See "What happens in the first session" below.

## Step 2 &mdash; Run it (commands, parameters, limitations)

After the wizard scaffolds the instance, bootstrap it, launch a runtime, and paste the kickoff prompt.
Commands are shown for both platforms.

**macOS / Linux:**

```bash
cd /path/to/my-project
./setup.sh                 # one shot: creates .venv, installs deps, runs evals — expect all cases green
cursor .                   # open your AI coding assistant here (or: claude, or: cortex for "Coco")
# then paste KICKOFF_PROMPT.md as your first message (runtime wiring: docs/RUNTIMES.md)
```

**Windows (PowerShell):**

```powershell
cd C:\path\to\my-project
.\setup.ps1                # same one shot; uses py -3 / python under the hood
cursor .                   # or: claude, or: cortex
# then paste KICKOFF_PROMPT.md as your first message
```

Prefer a non-interactive scaffold? Skip the wizard and use `./scaffold.sh /path --git --persona
persona/PERSONA.md` (`.\scaffold.ps1` on Windows). To spawn further instances later, run
`./start.sh <target-dir> --name THE_<NAME> --alias <Alias>` (`.\start.ps1` on Windows).

### What happens in the first session

Pasting `KICKOFF_PROMPT.md` starts a **governed** flow &mdash; the agent proposes and waits, it does not run
off on its own:

1. **Visual identity.** The session researches your persona archetype and proposes the icon theme
   (`persona/ICON_THEME.md`), then **stops for your approval** &mdash; a human-in-the-loop write gate. On
   your OK it writes the theme and refreshes the dashboard.
2. **Pattern selection.** It runs `/pattern-select` to score the task and pick the agent topology.
3. **TEAM BRIEF.** It presents an execution plan &mdash; a feature-score table, the decision walk in plain
   sentences, and an **execution-DAG** (directed acyclic graph) written to `.cortex/state/EXECUTION_PLAN.md`
   naming every agent, its branch, and **the model chosen for its task (or the combination of models)** &mdash;
   then **stops**. Nothing executes until you reply `approved`.

### Limitations &amp; gotchas

- **The `.venv` is mandatory.** `setup.sh`/`setup.ps1` create it because a bare `pip install` fails under
  **PEP 668 (externally-managed-environment)** on modern macOS/Linux.
- **The scaffold won't overwrite an existing instance** without `--force` (a deliberate clobber guard).
- **Headless `cortex exec` is unavailable on some Snowflake subscription tiers**, so Cortex Code ("Coco")
  runs interactively; the coding agent drives it over A2A rather than shelling out to it.
- **The theme song is strictly opt-in** &mdash; there is no default track.
- **Snowflake credentials** go in `connections.toml` (permissions `0600`, never committed) and are needed
  only when the SQL tools actually run.

## Step 3 &mdash; Feedback loop &amp; ad-hoc features

### The feedback loop

Record what worked and what didn't so the framework improves against real evals (full explanation in
[`docs/FEEDBACK.md`](docs/FEEDBACK.md)):

```bash
# log a verdict — source is where it came from; verdict is keep / fix / regress
python3 .cortex/tools/feedback.py add --source human --subject pattern-select \
        --verdict fix --note "picked parallel where pipeline was right" --suggested-eval

python3 .cortex/tools/feedback.py list                 # newest-first table
python3 .cortex/tools/report.py                        # tool-call counts, error rates, gates, open evals
```

The binding rule: every `fix`/`regress` entry marked `--suggested-eval` must become a case in
`evals/tasks.jsonl` before the next phase gate &mdash; the gate does not pass with suggested evals still open.

### Ad-hoc features

- **Skills** (invoke as `$name` or `/name`): `$pattern-select` (choose the topology),
  `$team-brief` (present the execution plan for approval), `$handoff` (build an A2A task envelope for
  another agent), `$coco-teammate` (dispatch to Cortex Code for Snowflake ground truth),
  `$knowledge-representation` (semantic view vs. knowledge graph vs. ontology).
- **HITL gate review:** `python3 .cortex/tools/gate_review.py [--batch]` &mdash; the human-side approval UI for
  write gates. It refuses non-interactive input on purpose, so only a human at a terminal can approve.
- **Grow the tree:** spawn further framework instances with `./start.sh` / `.\start.ps1` (Step 2).

## Repo map &mdash; what each folder does, and how much of it you take

```text
.
├── .cortex/{agents,skills,hooks,tools,team,mcp,state}/
├── context_manager/
├── harness/
├── packaging/
├── boilerplate/
├── persona/
├── contracts/
├── evals/
├── tests/
├── docs/
├── scaffold.sh|ps1
├── start.sh|ps1
├── tools/
└── templates/
```

| Folder | Purpose | Mode(s) |
|---|---|---|
| `.cortex/` | The agent layer: `agents/` (roles + topology templates), `skills/` (incl. knowledge-representation), `hooks/` (gates.policy.json), `tools/` (SQL tools, gate_review, coco_dispatch), `team/`, `mcp/`, `state/` (PLAN, DECISIONS, EXECUTION_PLAN, mailboxes, traces &mdash; runtime, mostly gitignored) | whole &middot; &agrave; la carte |
| `context_manager/` | The algorithms, dependency-free stdlib Python: `budget.py` (tier budgets), `scoring.py`/`selector.py` (fused scoring + MMR), `compactor.py` (hysteresis), `envelopes.py` (A2A), `embeddings.py` (Cortex, needs creds) | &agrave; la carte |
| `harness/` | `runner.py` &mdash; headless agent loop: AGENT.md &rarr; budgets &rarr; memory &rarr; your agent CLI (set `AGENT_CLI`; swappable executor) | whole &middot; &agrave; la carte |
| `packaging/` | Distribution builders, local build only: `build_plugin.py` (Cortex Code plugin), `build_native_app.py` (Native App project) | &agrave; la carte &middot; snowflake-side |
| `scaffold.sh\|ps1` | Non-interactive instance spawn (`--persona`); `start.sh\|ps1` + `tools/` + `templates/` are the guided wizard on top | whole |
| `boilerplate/` | What scaffold copies into every new instance (carries the full kit above) | whole |
| `persona/` | `PERSONA.md` &mdash; the archetype, mapped to enforced mechanisms; `ICONS.md`/`ICON_THEME.md` &mdash; the persona icon kit | whole |
| `contracts/` | Per-role summary contracts + `envelope.schema.json` | &agrave; la carte |
| `evals/` | `run_evals.py` + `tasks.jsonl` &mdash; 8 cases, patterns + guardrails | whole &middot; &agrave; la carte |
| `tests/` | Unit tests: envelopes, harness, embeddings, kr scoring, packaging, wizard | &mdash; |
| `docs/` | GUIDE, PATTERNS, HITL, A2A-PROTOCOL, FEEDBACK, SECURITY, &hellip; + the interactive dashboard | &mdash; |

### Take the whole framework, or just the components

Each mode also has a click-to-expand **setup &amp; use** guide on the
[dashboard's repo map](docs/index.html).

| Mode | You get | You need |
|---|---|---|
| **The whole framework** | A complete instance via `./start.sh` (guided wizard) or `./scaffold.sh /path --git --persona …` &mdash; Windows: `.\start.ps1` / `.\scaffold.ps1`. Agents, gates, context manager, mailboxes, evals, dashboard, all wired. | python3 + `./setup.sh` (Windows: `.\setup.ps1`); Snowflake credentials only once the SQL tools are used |
| **&Agrave; la carte** | `context_manager/` standalone on the stdlib (only `embeddings.py` wants credentials &mdash; it degrades to the lexical scorer without them); the SQL tools + gate policy as a governed-SQL layer; `.cortex/skills/` dropped into any agent-runtime setup &mdash; or shipped as a plugin via `packaging/build_plugin.py`. | python3 only &mdash; plus `snowflake-connector-python` + `connections.toml` for the SQL layer |
| **Snowflake-side only** | A snow CLI Native App project from `packaging/build_native_app.py`: application roles mirroring the RO/RW design, trace/event tables, a `core.embed_text` wrapper. | the snow CLI &mdash; and a human at the G3 gate: build is local-only, deploying runs SQL against your account |

## Packaging

Package the framework for distribution &mdash; the CLI layer as a Cortex Code plugin, the Snowflake layer as a
Native App project. macOS/Linux shown; on Windows use `py -3` in place of `python3`.

```bash
# package the CLI layer as a Cortex Code plugin
python3 packaging/build_plugin.py            # → dist/plugin/<name>/ (name = IDENTITY.md alias)
cortex plugin validate dist/plugin/<name>    # confirm it's well-formed
cortex plugin install dist/plugin/<name>     # or ship the dir / a git URL to teammates

# package the Snowflake server layer as a Native App project
python3 packaging/build_native_app.py        # → dist/native_app/<name>/
# deploying it runs SQL against your account — G2/G3 gate applies:
# snow app deploy && snow app run   (after human gate approval)
```

`dist/` is build output &mdash; gitignored, never committed; rebuild from source instead. Full flags,
provenance files, and the hooks/MCP opt-in warning live in [`packaging/README.md`](packaging/README.md).

## Go deeper

- **[The interactive dashboard](docs/index.html)** &mdash; everything, drillable
- [ARCHITECTURE.md](ARCHITECTURE.md) &mdash; the C4 (Context/Containers/Components)-style architecture map: components, standards alignment, current implementation status
- [docs/GUIDE.md](docs/GUIDE.md) &mdash; the full explanation; sections 1&ndash;4 are the ground rules
- [docs/PATTERNS.md](docs/PATTERNS.md) &mdash; the eight topologies and the scored decision tree
- [docs/HITL.md](docs/HITL.md) &mdash; gate classes G0&ndash;G3 and the approval-file protocol
- [docs/FEEDBACK.md](docs/FEEDBACK.md) &mdash; the feedback loop and its binding rule
- [docs/A2A-PROTOCOL.md](docs/A2A-PROTOCOL.md) &mdash; envelopes, mailboxes, delivery rules
- [docs/CONCURRENCY.md](docs/CONCURRENCY.md) &mdash; the parallel payoff test and single-writer rules
- [packaging/README.md](packaging/README.md) &mdash; plugin + Native App distribution
- [GOVERNANCE.md](GOVERNANCE.md) &middot; [LICENSE](LICENSE)

## Requirements

Python 3.10+ (`./setup.sh` / `setup.ps1` creates the venv; `snowflake-connector-python` for live SQL) &middot; any AI
coding assistant or the Cortex Code CLI &middot; embeddings pluggable with a dependency-free lexical fallback.

## Open source alignment

Licensed under [Apache-2.0](LICENSE); governance in [GOVERNANCE.md](GOVERNANCE.md); aims to meet the entry bars of
the [LF AI & Data Sandbox](https://lfaidata.foundation/services/) and the [OSI Open Source AI Definition](https://opensource.org/ai).
