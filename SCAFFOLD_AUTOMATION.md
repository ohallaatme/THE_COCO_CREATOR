# SCAFFOLD_AUTOMATION — scripting the wizard to scaffold a new instance

Step-by-step instructions for automating the framework scaffold of a new
directory — no interactive prompts, suitable for agents, CI, or a one-line
paste. The wizard itself is `tools/start_wizard.py`, always invoked through
`./start.sh` (Windows: `start.ps1`). Interactive use is documented in
docs/GUIDE.md; this file covers the non-interactive path only.

## 1. Prerequisites (once per machine)

```bash
cd <framework-repo>   # this repo ("Geppetto" / THE_COCO_CREATOR)
./setup.sh            # creates .venv, installs requirements.txt, verifies evals 3/3
```

`start.sh` needs only `python3` on PATH; the venv is for the framework's own
tools and tests.

## 2. The non-interactive invocation

`--yes` accepts every default and never prompts. Any field that has **no
default must be passed as a flag** or the run fails loudly
(`missing required flag --<name>`). Nothing is half-scaffolded on failure:
validation happens before any file is written.

```bash
./start.sh <target-dir> \
  --name THE_<NAME>                 # required: formal name
  --alias <Alias>                   # required: single-word alias
  --persona-name <Name>             # required: persona archetype name
  --persona-desc "<one paragraph>"  # required
  --task "<the mission free-text>"  # required
  --project-type coding             # default: coding | coco | combined
  --scope-file <path.md>            # or --scope "<text>"; default: derive-it-yourself
  --first-task "<text>"             # default: Phase 0 bring-up
  --palette lilac                   # default lilac | emerald | glacier | tangerine
                                    #   (or --accent "#RRGGBB" instead)
  --repo <url>                      # default: the alias as a placeholder
  --theme-song "Artist — Title"     # omit entirely for no theme song (opt-in)
  --git                             # git init the target if not already a repo
  --yes
```

| Flag | Required with `--yes`? | Default |
|---|---|---|
| `--name` | yes | — |
| `--alias` | yes | — |
| `--persona-name` | yes | — |
| `--persona-desc` | yes | — |
| `--task` | yes | — |
| `--project-type` | no | `coding` |
| `--scope` / `--scope-file` | no | derive scope from mission + docs/BUILD_PLAN.md |
| `--first-task` | no | Phase 0 bring-up (evals, SQL tools, HITL gate, policy) |
| `--palette` / `--accent` | no | `lilac` |
| `--repo` | no | the alias (placeholder) |
| `--theme-song` | no | none — strictly opt-in |

`--scope-file` is the right choice when the target repo already has design
docs: point it at an ARCHITECTURE.md/design.md (or a file you assemble from
them) and its full content becomes the kickoff scope.

## 3. What gets generated in the target

```
<target>/
  AGENTS.md, GOVERNANCE.md, docs/, .cortex/, contracts/, harness/,
  context_manager/, evals/, tools/, templates/, setup.sh|ps1   ← boilerplate copy
  persona/PERSONA.md      ← rendered persona (overwrites the placeholder)
  IDENTITY.md             ← formal name + alias block
  AGENT.md                ← instance-branded entry point (loaded first by any runtime)
  docs/index.html         ← themed dashboard with the planned build graph
  KICKOFF_PROMPT.md       ← identity, mission + scope, LAUNCH guidance,
                            first task (routed through /pattern-select),
                            model guidance, TEAM BRIEF approval gate
```

The `LAUNCH` section of KICKOFF_PROMPT.md tells you which terminal(s) to
open, driven by `--project-type`: coding → one AI-coding-assistant
terminal; coco ("snowflake" accepted as a legacy alias) → one Cortex Code
("Coco") terminal; combined → both, via A2A. Only runtime-relevant files are
placed (a coco-only instance gets no coding-runtime adapter files).

## 4. Scaffolding into an EXISTING, non-empty directory

Supported and additive. Mechanics (`scaffold.sh`):

- If the target already contains **AGENTS.md** the scaffold refuses:
  `error: <target> already contains AGENTS.md (use --force to overwrite
  framework files)`. That check is the "is this already an instance?" probe.
- `--force` overwrites **framework** files only; instance-owned content
  (your code, docs, state) is preserved.
- A target without AGENTS.md — e.g. an existing prototype repo — scaffolds
  cleanly around the existing content; nothing outside the framework file
  set is touched.
- If the target is already a git repo, omit `--git` (it only `git init`s
  when needed).

## 5. Ground rule 9 — the scaffold lands on a branch, not main

Every instance repo uses the framework's branch → PR → owner-review flow
(AGENTS.md ground rule 9). When the target is an existing repo:

```bash
git -C <target-dir> checkout -b framework-instance   # 1. branch first
./start.sh <target-dir> ... --yes                    # 2. then scaffold
git -C <target-dir> add -A && git -C <target-dir> commit ...
# 3. push, open a PR, owner reviews the generated persona/kickoff wording
```

## 6. Post-scaffold checklist

1. Review the generated `KICKOFF_PROMPT.md` — the persona/scope wording is a
   proposal until the owner approves it (in the PR, per rule 9).
2. If the target had its own agent entry points (e.g. a nested instructions
   file), reconcile: the new root `AGENT.md` must point at them, not shadow
   them.
3. `cd <target>`, run `./setup.sh`, open the terminal(s) named in LAUNCH,
   and paste `KICKOFF_PROMPT.md` as the first message.
4. First session must run `/pattern-select` on the first task and record the
   choice in `.cortex/state/PLAN.md` (ground rule 1).

## 7. Worked example — THE_PAINTER "Michelangelo"

Converting the existing prototype at `~/Documents/THE_PAINTER` (a git repo
with its own `src/` monorepo, no root AGENTS.md) into an instance:

```bash
git -C ~/Documents/THE_PAINTER checkout -b framework-instance

./start.sh ~/Documents/THE_PAINTER \
  --name THE_PAINTER \
  --alias Michelangelo \
  --persona-name Michelangelo \
  --persona-desc "Master craftsman of the Renaissance workshop: studies a source dashboard the way a sculptor studies marble, then liberates the figure within — a canonical IR — and renders it in React with verified fidelity. Patient with detail, ruthless about parity: it is not finished until it matches the original, measure for measure." \
  --task "Compile Tableau .twb/.twbx workbooks into a governed React web architecture on Snowpark Container Services, through the three-contract Painter IR (SemanticSpec / PresentationSpec / HydrationPlan)" \
  --project-type coding \
  --scope-file /tmp/painter-scope.md \
  --first-task "Tableau .twb/.twbx -> React/SPCS compiler: corpus generator, twb-parse skill + extractor, Tableau registry + design system, renderer/codegen (parallel K=4, fan-in reducer, evaluator-optimizer on producing stages)" \
  --palette tangerine \
  --repo https://github.com/ohallaatme/THE_PAINTER \
  --yes
```

No `--git` (already a repo), no `--force` (no root AGENTS.md yet), no
`--theme-song` (opt-in). The scope file is assembled from the prototype's
`src/docs/design.md` plus the approved build plan.
