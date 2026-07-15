# packaging/ — Snowflake distribution builders

Turns a framework instance (this repo, or any instance produced by
`scaffold.sh`) into two distributable artifacts. **The scripts BUILD files on
local disk only: zero deploys, zero SQL execution, zero network calls.**
Anything that touches a live account (`cortex plugin install`,
`snow app deploy`, account-side grants) is a separate human step behind the
framework's HITL gates (docs/HITL.md): plugin installs carrying hooks/MCP are
G2-class, deploys and grants are G3.

Build outputs land in `dist/` (gitignored — build outputs are never
committed; rebuild from source instead).

## The two artifacts, and why the split

| Artifact | Builder | Carries | Distribution |
|---|---|---|---|
| Cortex Code plugin | `build_plugin.py` | CLI-side surface: skills, commands, optionally agents/hooks/MCP | `cortex plugin install <dir/git-url>` — the daily-use unit |
| snow CLI Native App project | `build_native_app.py` | Snowflake-resident objects: application roles, versioned schema, trace/event tables, Cortex function wrappers | `snow app deploy` / `snow app run` post-gate — optional add-on |

Rationale (from the 2026-07-12 A2A consult with "Coco", Cortex Code): the
Native App Framework is the right vehicle ONLY for objects that live in a
Snowflake account. The `.cortex/` tree, `context_manager/`, scaffold and docs
are files a developer edits — they stay git/plugin-distributed. Server-side
state (the Phase-2 "ship traces to a Snowflake event table" backlog item, the
THE_MASTER_RO/RW-style RBAC surface, Cortex function wrappers) belongs in
setup.sql inside an application package. Hence BOTH, loosely coupled, and
neither builder deploys anything.

## Usage

```
python3 packaging/build_plugin.py     [--source DIR] [--name kebab-case]
                                      [--version X.Y.Z] [--out DIR]
                                      [--include agents,hooks,mcp]
python3 packaging/build_native_app.py [--source DIR] [--name kebab-case]
                                      [--version X.Y.Z] [--out DIR]
```

Defaults: `--source` = the repo containing the script; `--name` = the
IDENTITY.md alias, lowercased (validated against `^[a-z][a-z0-9-]*$`);
`--out` = `<source>/dist/plugin` / `<source>/dist/native_app`. The plugin
default includes **skills + commands only**; agents, hooks and `.mcp.json`
are opt-in via `--include`.

Each build writes a provenance file (`PLUGIN_BUILD.json` /
`NATIVE_APP_BUILD.json`): source path, git commit, UTC timestamp, included
components, file count and bytes. Rebuilds are idempotent (same file set).

### Security: hooks and MCP are opt-in for a reason

Hooks execute code on the installing machine; each MCP server is an egress
path. A plugin that bundles them expands the consumer's attack surface, so
`--include hooks,mcp` appends a warning to the manifest description and the
build summary: **treat installing such a plugin like the framework's G2
MCP-registration gate — review `hooks/` and `.mcp.json` first.**

## Consuming the artifacts

Plugin (per Coco; install subcommand verified locally):

```
cortex plugin install dist/plugin/<name>     # or a git URL / marketplace name
cortex plugin enable <name>                  # skills invoked as <name>:<skill>
```

Project-scoped installs can instead sit at `.cortex/plugins/<name>/`.

Native App (requires the snow CLI; **G3 dual-approval gate first**):

```
cd dist/native_app/<name>
snow app deploy      # uploads artifacts to the stage        [G3]
snow app run         # creates/updates the application       [G3]
```

`snowflake.local.yml` (copy from the `.example`) carries per-developer
overrides and stays untracked via the generated `.gitignore`.

## Coco consult — verification ledger

Source: A2A envelope `result-task-891da609a9414efcb289d0f9e6c09373`
(2026-07-12); Coco marked all claims CONFIRMED against Snowflake docs. Per
the framework rule that teammate claims are verified against ground truth
where possible, each claim is marked:
✔ verified locally · ◐ consistent with local evidence · ✱ taken on Coco's
confirmation (unverifiable on this machine).

| # | Claim | Status | Evidence |
|---|---|---|---|
| 1a | `cortex plugin install <source>` accepts local dir / marketplace / git | ✔ | `cortex plugin --help` (CLI installed here) lists exactly that |
| 1b | Manifest at `.cortex-plugin/plugin.json`, required kebab-case `name` | ✔ | `cortex plugin validate` on a built plugin: "Plugin 'geppetto' is valid." |
| 1c | Auto-discovered `skills/` (SKILL.md per folder), `commands/`, `agents/`, `hooks/hooks.json`, `.mcp.json` | ✔ | Same validation run checks each subdirectory by name and schema (it flagged agent/hook/MCP format issues until the builder emitted host-valid forms — see decisions below) |
| 1d | Local/project plugins at `.cortex/plugins/<name>/` | ◐ | Consistent with this repo's local `cortex/plugins/` state dir; not exercised (installing is out of scope) |
| 2 | Native App = vehicle for Snowflake-resident objects only; `.cortex/`/`context_manager/`/scaffold/docs stay git-distributed | ✱ (+judgment) | No snow CLI here; split adopted as sound architecture |
| 3 | `snowflake.yml` definition_version 2, application package/application entities, artifacts src/dest, manifest path, stage, meta role/warehouse/post_deploy; `snow app deploy/run/bundle`; gitignored `snowflake.local.yml` | ✱ | `snow` CLI not installed on the build machine (`which snow` — not found); shapes generated exactly as Coco specified |
| 4 | Ship BOTH: plugin for CLI-side, Native App project for server-side | ✔ (as built) | This directory implements it; format claims covered by 1x/3 above |

Extra ground truth found while verifying (not from the consult):

- `cortex plugin validate <path>` exists and was used as the local oracle
  for every plugin-format decision above (read-only, local).
- `.cortex-plugin/activation.md` makes a disabled install discoverable; the
  validator warns when it is missing and the warning clears only with the
  file in `.cortex-plugin/` (✔ verified locally). The builder generates it.

## Build-time format decisions (recorded per the verification duty)

1. **`agents/_patterns/` excluded from plugin `agents/`** — those files are
   topology documentation without YAML front matter, not agent definitions;
   the validator would reject them. Role agents (`.cortex/agents/*/AGENT.md`)
   are included (with `--include agents`) flattened to `agents/<name>.md`.
2. **Folded YAML scalars flattened** — the validator's YAML parser rejects
   `description: >` blocks; the builder rewrites them to single-line quoted
   scalars in plugin agent copies. Source AGENT.md files are untouched.
3. **hooks.json schema transformed** — the instance format
   (`{"matcher", "command"}`) is rewritten to the plugin schema the validator
   requires (`{"matcher", "hooks": [{"type": "command", ...}]}`), with script
   paths rewritten from `.cortex/hooks/scripts/` to plugin-relative
   `hooks/scripts/` (scripts are copied alongside). Runtime path resolution
   is host-dependent — one more reason installs of hook-bearing plugins get
   gate-class review.
4. **MCP servers get an explicit `type`** — the validator requires
   `stdio`/`http`/`sse`; the builder infers `stdio` for `command` servers,
   `http` for `url` servers.
5. **`setup.sql` is a template with real DDL** — application roles mirroring
   the THE_MASTER_RO/RW least-privilege design, trace tables whose columns
   mirror docs/OBSERVABILITY.md JSONL schemas 1:1, and a
   `core.embed_text` wrapper over `SNOWFLAKE.CORTEX.EMBED_TEXT_1024`. Teams
   customize section 4 before any (G3-gated) deploy.
