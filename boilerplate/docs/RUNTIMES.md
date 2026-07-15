# Wiring your runtime

The framework is runtime-agnostic. `AGENT.md` at the repo root is the
canonical entry point; every runtime just needs to load it first. Nothing
runtime-branded ships in this repo — each assistant gets a one-line adapter,
created by you (or by the start wizard when you pick a project type).

## Cursor

Pre-wired: the shipped `.cursorrules` file points at `AGENT.md`. Nothing to do.

## Claude Code

Claude Code auto-loads a file named `CLAUDE.md`. Create a one-line pointer
(this repo deliberately does not ship one):

```bash
printf '# Entry point\nRead AGENT.md — the canonical agent entry point for this project.\n' > CLAUDE.md
```

Optional — lifecycle hooks (gates, tool logging, compaction guard, session
start) are implemented runtime-neutrally in `.cortex/hooks/` and
`.cortex/hooks/scripts/`. To activate them in Claude Code, create
`.claude/settings.json` with:

```json
{
  "hooks": {
    "PreToolUse": [
      {"matcher": "Bash|Write|Edit|mcp__.*",
       "hooks": [{"type": "command", "command": "python3 .cortex/hooks/scripts/pre_tool_gate.py"}]}
    ],
    "PostToolUse": [
      {"matcher": "*",
       "hooks": [{"type": "command", "command": "python3 .cortex/hooks/scripts/post_tool_log.py"}]}
    ],
    "PreCompact": [
      {"matcher": "*",
       "hooks": [{"type": "command", "command": "python3 .cortex/hooks/scripts/pre_compact_check.py"}]}
    ],
    "SessionStart": [
      {"matcher": "*",
       "hooks": [{"type": "command", "command": "python3 .cortex/hooks/scripts/session_start.py"}]}
    ]
  }
}
```

Slash commands live runtime-neutrally in `.cortex/commands/` (e.g.
`pattern-select.md`); copy or symlink them to `.claude/commands/` if you want
them as Claude Code slash commands. Per-role agent definitions are canonical
at `.cortex/agents/<role>/AGENT.md` and can be adapted into
`.claude/agents/<role>.md` front-matter stubs if you use Claude Code
subagents.

## Cortex Code ("Coco")

Cortex Code reads the `.cortex/` tree natively in this framework's
conventions: hooks from `.cortex/hooks/hooks.json` (its event names map
one-to-one onto the lifecycle events above), commands from
`.cortex/commands/`, skills from `.cortex/skills/`. Open the repo with
`cortex` and paste `KICKOFF_PROMPT.md` as the first message.

## Any other assistant

If it loads a configurable instructions file, point that file at `AGENT.md`.
If it supports MCP (Model Context Protocol), `.mcp.json` at the repo root
declares the framework's servers. At minimum: paste the contents of
`AGENT.md` as your first message.
