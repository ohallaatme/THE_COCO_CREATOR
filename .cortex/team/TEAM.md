# Team Roster & Canonical Color System

The named personas and role agents that operate in this repo, with the
canonical color assigned to each. Naming convention (THE_&lt;NAME&gt; + quoted
alias) is defined in `IDENTITY.md`.

## Roster

| Persona | Alias | Role | Runtime | Color | Hex | ANSI-256 |
|---|---|---|---|---|---|---|
| THE_COCO_CREATOR | "Geppetto" | Framework identity & orchestrator | any agent runtime | amber | `#E8A33D` | 214 |
| The coding agent | "Coder" | Builder-orchestrator sessions | any AI coding assistant | coral | `#E06C4F` | 173 |
| Cortex Code | "Coco" | Snowflake data-expert teammate | cortex CLI + ACP | teal | `#2E8B8B` | 30 |
| explorer | — | Read-only mapping subagent | either | sky | `#4F86C6` | 68 |
| reviewer | — | Critique + fan-in reducer | either | violet | `#7C5CBF` | 97 |
| builder | — | Sole write-privileged role | either | green | `#4C9A6A` | 71 |

## Usage rules

1. These colors are canonical everywhere an agent is represented visually:
   dashboards, report tooling, PR labels, and future TUIs. Do not invent
   per-surface variants.
2. One color per agent. A hue identifies exactly one roster entry; never
   reuse a team hue for anything else.
3. Semantic status colors (success / warn / fail) are a separate palette and
   never reuse team hues — a green status light is not the builder, and the
   builder's green carries no "success" meaning.
4. Naming convention for personas (THE_&lt;NAME&gt; plus a quoted alias, e.g.
   THE_COCO_CREATOR "Geppetto") is defined in `IDENTITY.md`; this file owns only
   the roster and colors.
