#!/usr/bin/env bash
# Scaffold the agentic framework into a target directory.
# Usage: ./scaffold.sh <target-dir> [--force] [--git] [--persona <file.md>]
#   --force            overwrite existing framework files in the target
#   --git              run `git init` in the target if it is not already a repo
#   --persona <file>   copy <file> to <target>/persona/PERSONA.md
#                      (omitted: a placeholder PERSONA.md skeleton is written)
set -euo pipefail

usage() { echo "Usage: $0 <target-dir> [--force] [--git] [--persona <file.md>]" >&2; exit 1; }

TARGET="${1:-}"; [ -n "$TARGET" ] || usage
shift || true
FORCE=0; GIT=0; PERSONA=""
while [ $# -gt 0 ]; do
  case "$1" in
    --force)   FORCE=1 ;;
    --git)     GIT=1 ;;
    --persona) shift; PERSONA="${1:-}"; [ -n "$PERSONA" ] || usage ;;
    *) usage ;;
  esac
  shift
done

if [ -n "$PERSONA" ] && [ ! -f "$PERSONA" ]; then
  echo "error: persona file not found: $PERSONA" >&2; exit 1
fi

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/boilerplate"
[ -d "$SRC" ] || { echo "error: boilerplate/ not found next to this script" >&2; exit 1; }

mkdir -p "$TARGET"
TARGET="$(cd "$TARGET" && pwd)"

# Refuse to clobber unless --force
if [ -e "$TARGET/AGENTS.md" ] && [ "$FORCE" -ne 1 ]; then
  echo "error: $TARGET already contains AGENTS.md (use --force to overwrite framework files)" >&2
  exit 1
fi

# Copy, preserving structure; with --force, framework files overwrite,
# but user content elsewhere in the target is never touched.
if command -v rsync >/dev/null 2>&1; then
  rsync -a "$SRC"/ "$TARGET"/
else
  cp -R "$SRC"/. "$TARGET"/
fi

chmod +x "$TARGET"/.cortex/hooks/scripts/*.py 2>/dev/null || true

# Persona: copy the supplied file, or write a placeholder skeleton.
mkdir -p "$TARGET/persona"
if [ -n "$PERSONA" ]; then
  cp "$PERSONA" "$TARGET/persona/PERSONA.md"
else
  cat > "$TARGET/persona/PERSONA.md" <<'PERSONA_MD'
# <Persona Name>

<!-- Fill this in: name the persona archetype for this framework instance
     and describe it. The persona guides design; agents never roleplay it
     at users. See IDENTITY.md for the naming standard. -->

<Intro paragraph: the archetype(s) and the arc they trace.>

## Archetypal Roles

### <Role 1>

### <Role 2>

## Operational Mapping

| Story beat | Framework mechanism |
|---|---|
| <beat> | <mechanism> |

## Design Standards

- The persona guides design; agents never roleplay it at users.
PERSONA_MD
fi

if [ "$GIT" -eq 1 ] && [ ! -d "$TARGET/.git" ]; then
  git -C "$TARGET" init -q
  cat >> "$TARGET/.gitignore" <<'GI'
.DS_Store
__pycache__/
*.pyc
.venv/
connections.toml
.env
*.p8
*.pem
rsa_key*
.cortex/state/traces/
.cortex/state/tool-log/
.cortex/state/locks/
.cortex/state/gates/*.json
.cortex/state/messages/**/*.json
cortex/
# Local runtime adapters are user-created, never committed (docs/RUNTIMES.md);
# the shipped entry point is AGENT.md.
CLAUDE.md
.claude/
GI
fi

cat <<NEXT
Scaffolded agentic framework into: $TARGET

Next steps:
  1. cd "$TARGET" && ./setup.sh   # one-shot: .venv + deps + eval check (Windows: setup.ps1)
  2. Open your agent runtime:  cortex, cursor, claude, ...  (wiring: docs/RUNTIMES.md)
  3. Start any task with:    \$pattern-select <describe your task>
  4. Edit .cortex/hooks/gates.policy.json to fit your risk policy.
  5. Register MCP servers in .cortex/mcp/mcp.json (G2 gate applies).
Docs: docs/PATTERNS.md, docs/CONCURRENCY.md, docs/HITL.md, docs/A2A-PROTOCOL.md
NEXT
