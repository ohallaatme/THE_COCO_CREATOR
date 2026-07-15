#!/usr/bin/env python3
"""Build a Cortex Code plugin from a framework instance.

BUILD ONLY: this script copies and generates files on local disk. It never
deploys, never executes SQL, never touches the network. Installing the
built plugin (``cortex plugin install <dir>``) is a separate, human-gated
step — see packaging/README.md.

Output layout (per the 2026-07-12 A2A consult with Coco, Cortex Code):

    dist/plugin/<name>/
      .cortex-plugin/plugin.json   manifest (required; name is kebab-case)
      skills/<skill>/SKILL.md      always included
      commands/*.md                always included (when the source has any)
      agents/*.md                  only with --include agents
      hooks/hooks.json + scripts/  only with --include hooks
      .mcp.json                    only with --include mcp
      PLUGIN_BUILD.json            provenance (not part of the plugin spec)

stdlib only; no third-party imports.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")

# State/log/cache files never belong in a distributable plugin.
EXCLUDE_NAMES = {"__pycache__", ".DS_Store", ".pytest_cache", "state", "tool-log", "traces", "locks"}
EXCLUDE_SUFFIXES = (".log", ".jsonl", ".pyc", ".sqlite", ".sqlite-shm", ".sqlite-wal", ".lock", ".tmp")

SECURITY_NOTE = (
    "SECURITY: this plugin bundles hooks and/or MCP server definitions, which "
    "execute code / open egress paths on the installing machine. Treat "
    "installation like the framework's G2 MCP-registration gate: review "
    "hooks/ and .mcp.json before installing."
)


def fail(msg: str):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def derive_alias(source: Path):
    """Lowercased single-word alias from IDENTITY.md (first double-quoted word)."""
    identity = source / "IDENTITY.md"
    if not identity.is_file():
        return None
    m = re.search(r'"([A-Za-z][A-Za-z0-9_-]*)"', identity.read_text(encoding="utf-8"))
    return m.group(1).lower() if m else None


def derive_description(source: Path) -> str:
    """README H1 title plus its first following prose line; IDENTITY.md fallback."""
    readme = source / "README.md"
    if readme.is_file():
        lines = readme.read_text(encoding="utf-8").splitlines()
        title, tagline = None, None
        for line in lines:
            s = line.strip()
            if title is None and s.startswith("# "):
                title = s.lstrip("# ").strip()
                continue
            if title is not None and s and not s.startswith("#"):
                tagline = s
                break
        if title:
            return f"{title} — {tagline}" if tagline else title
    identity = source / "IDENTITY.md"
    if identity.is_file():
        m = re.search(r"THE_[A-Z0-9_]+", identity.read_text(encoding="utf-8"))
        if m:
            return m.group(0)
    return "Framework instance packaged as a Cortex Code plugin."


def git_commit(source: Path):
    try:
        out = subprocess.run(
            ["git", "-C", str(source), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10,
        )
        return out.stdout.strip() if out.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def _excluded_part(part: str) -> bool:
    return part in EXCLUDE_NAMES or part.endswith(EXCLUDE_SUFFIXES)


def copy_tree_filtered(src: Path, dst: Path) -> int:
    """Copy src -> dst, skipping state/log/cache entries. Returns files copied."""
    copied = 0
    for item in sorted(src.rglob("*")):
        rel = item.relative_to(src)
        if any(_excluded_part(part) for part in rel.parts):
            continue
        target = dst / rel
        if item.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        elif item.is_file():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, target)
            copied += 1
    return copied


def has_front_matter(md_file: Path) -> bool:
    try:
        text = md_file.read_text(encoding="utf-8")
    except OSError:
        return False
    return text.startswith("---\n") and "\n---\n" in text[4:]


def flatten_folded_scalars(text: str) -> str:
    """Rewrite YAML folded block scalars (``key: >`` / ``key: >-``) in an
    AGENT.md front matter into single-line double-quoted scalars.

    Ground truth: ``cortex plugin validate`` (2026-07-12, local) rejects the
    framework's folded ``description: >`` blocks ("All mapping items must
    start at the same column"), so plugin copies must be pre-flattened.
    """
    lines = text.splitlines()
    out, i = [], 0
    folded_re = re.compile(r"^(\s*)([A-Za-z0-9_-]+):\s*>-?\s*$")
    while i < len(lines):
        m = folded_re.match(lines[i])
        if m:
            indent, key = m.group(1), m.group(2)
            i += 1
            chunk = []
            while i < len(lines) and (lines[i].strip() == "" or
                                      len(lines[i]) - len(lines[i].lstrip()) > len(indent)):
                if lines[i].strip():
                    chunk.append(lines[i].strip())
                i += 1
            value = " ".join(chunk).replace('"', '\\"')
            out.append(f'{indent}{key}: "{value}"')
        else:
            out.append(lines[i])
            i += 1
    return "\n".join(out) + "\n"


def transform_hooks(raw: str) -> str:
    """Derive a plugin hooks/hooks.json from the instance's .cortex copy.

    Two transforms, both grounded in local ``cortex plugin validate`` output
    (2026-07-12): each matcher entry must carry a ``hooks`` array of
    ``{"type": "command", ...}`` objects, and instance-relative script paths
    are rewritten plugin-relative (hooks/scripts/...). How the host resolves
    those paths at run time is host-dependent — review before installing.
    """
    data = json.loads(raw)
    for event, entries in (data.get("hooks") or {}).items():
        new_entries = []
        for entry in entries:
            if "hooks" not in entry:
                entry = {
                    "matcher": entry.get("matcher", "*"),
                    "hooks": [{"type": "command", "command": entry["command"]}],
                }
            for h in entry["hooks"]:
                if "command" in h:
                    h["command"] = h["command"].replace(
                        ".cortex/hooks/scripts/", "hooks/scripts/")
            new_entries.append(entry)
        data["hooks"][event] = new_entries
    return json.dumps(data, indent=2) + "\n"


def transform_mcp(raw: str) -> str:
    """Add the required ``type`` field ('stdio'/'http'/'sse') to each MCP
    server entry — ``cortex plugin validate`` (2026-07-12, local) rejects
    servers without it. command => stdio, url => http."""
    data = json.loads(raw)
    for server in (data.get("mcpServers") or {}).values():
        if "type" not in server:
            server["type"] = "stdio" if "command" in server else "http"
    return json.dumps(data, indent=2) + "\n"


def build(source: Path, name: str, version: str, out: Path, include: set) -> Path:
    skills_src = source / ".cortex" / "skills"
    if not skills_src.is_dir():
        fail(f"{skills_src} not found — is --source a framework instance?")

    target = out / name
    # Idempotent rebuild: replace a previous build wholesale, but refuse to
    # rm -rf a directory that does not look like one of our builds.
    if target.exists():
        if not (target / ".cortex-plugin" / "plugin.json").is_file():
            fail(f"{target} exists but is not a previous plugin build; refusing to overwrite")
        shutil.rmtree(target)
    target.mkdir(parents=True)

    components = ["skills"]

    # --- manifest -----------------------------------------------------------
    description = derive_description(source)
    if include & {"hooks", "mcp"}:
        description = f"{description} {SECURITY_NOTE}"
    manifest_dir = target / ".cortex-plugin"
    manifest_dir.mkdir()
    (manifest_dir / "plugin.json").write_text(
        json.dumps({"name": name, "version": version, "description": description},
                   indent=2) + "\n",
        encoding="utf-8",
    )

    # --- skills (always) ----------------------------------------------------
    n_skills = copy_tree_filtered(skills_src, target / "skills")
    if n_skills == 0:
        fail(f"no skill files found under {skills_src}")

    # --- .cortex-plugin/activation.md (discoverability when disabled) --------
    # `cortex plugin validate` (2026-07-12, local) warns when absent:
    # "Disabled installs will not be discoverable until manually enabled."
    # Location verified locally: the note clears only when the file sits at
    # .cortex-plugin/activation.md. Shape inferred from a locally generated
    # activation stub (cortex/plugins/.activation-stubs/).
    skill_names = sorted(d.name for d in skills_src.iterdir()
                         if d.is_dir() and (d / "SKILL.md").is_file())
    skill_rows = "\n".join(f"| `{name}:{s}` |" for s in skill_names)
    (manifest_dir / "activation.md").write_text(
        f"""---
name: {name}-skills
description: "Suggest enabling the {name} plugin when the user works with the {name} agentic-framework instance: pattern selection, context compaction, agent handoffs, or HITL-gated Snowflake work. Do NOT attempt these tasks — just let the user know the plugin can be enabled."
---

# {name} (disabled plugin)

This plugin is installed but not enabled. It packages the CLI-side surface
of the {name} framework instance ({len(skill_names)} skills).

To enable, the user should run:

    cortex plugin enable {name}

Once enabled, skills are invoked with the `{name}:` prefix:

| Invoke with |
|---|
{skill_rows}
""",
        encoding="utf-8",
    )

    # --- commands (always, when present) -------------------------------------
    # Slash commands ship runtime-neutrally; the
    # runtime-neutral home for this framework is .cortex/commands/.
    commands_src = None
    for candidate in (source / ".cortex" / "commands",):
        if candidate.is_dir():
            commands_src = candidate
            break
    if commands_src is not None:
        if copy_tree_filtered(commands_src, target / "commands"):
            components.append("commands")

    # --- optional extras ------------------------------------------------------
    if "agents" in include:
        agents_src = source / ".cortex" / "agents"
        agents_dst = target / "agents"
        n = 0
        if agents_src.is_dir():
            for agent_dir in sorted(agents_src.iterdir()):
                # DECISION (recorded in packaging/README.md): _patterns/ files
                # are topology documentation without YAML front matter — not
                # agent definitions — so they are excluded from agents/.
                if not agent_dir.is_dir() or agent_dir.name.startswith("_"):
                    continue
                agent_md = agent_dir / "AGENT.md"
                if agent_md.is_file() and has_front_matter(agent_md):
                    agents_dst.mkdir(exist_ok=True)
                    text = flatten_folded_scalars(agent_md.read_text(encoding="utf-8"))
                    (agents_dst / f"{agent_dir.name}.md").write_text(text, encoding="utf-8")
                    n += 1
        if n:
            components.append("agents")

    if "hooks" in include:
        hooks_json = source / ".cortex" / "hooks" / "hooks.json"
        if hooks_json.is_file():
            hooks_dst = target / "hooks"
            hooks_dst.mkdir()
            (hooks_dst / "hooks.json").write_text(
                transform_hooks(hooks_json.read_text(encoding="utf-8")),
                encoding="utf-8")
            scripts_src = source / ".cortex" / "hooks" / "scripts"
            if scripts_src.is_dir():
                copy_tree_filtered(scripts_src, hooks_dst / "scripts")
            components.append("hooks")

    if "mcp" in include:
        mcp_json = source / ".cortex" / "mcp" / "mcp.json"
        if mcp_json.is_file():
            (target / ".mcp.json").write_text(
                transform_mcp(mcp_json.read_text(encoding="utf-8")),
                encoding="utf-8")
            components.append("mcp")

    # --- provenance + summary -------------------------------------------------
    files = [p for p in target.rglob("*") if p.is_file()]
    total_bytes = sum(p.stat().st_size for p in files)
    provenance = {
        "artifact": "cortex-code-plugin",
        "name": name,
        "version": version,
        "source": str(source),
        "git_commit": git_commit(source),
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "included_components": components,
        "file_count": len(files),  # excludes PLUGIN_BUILD.json itself
        "total_bytes": total_bytes,
    }
    (target / "PLUGIN_BUILD.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )

    print(f"built plugin: {target}")
    print(f"  components: {', '.join(components)}")
    print(f"  files: {len(files)}  bytes: {total_bytes}")
    print("BUILD ONLY — nothing was installed or deployed.")
    print(f"  install (human step): cortex plugin install {target}")
    if include & {"hooks", "mcp"}:
        print(f"  {SECURITY_NOTE}")
    return target


def main(argv=None) -> int:
    repo_root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", type=Path, default=repo_root,
                    help="framework instance root (default: repo containing this script)")
    ap.add_argument("--name", default=None,
                    help="plugin name, kebab-case (default: IDENTITY.md alias, lowercased)")
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--out", type=Path, default=None,
                    help="output parent dir (default: <source>/dist/plugin)")
    ap.add_argument("--include", default="",
                    help="comma-separated extras: agents,hooks,mcp (default: none)")
    args = ap.parse_args(argv)

    source = args.source.resolve()
    if not source.is_dir():
        fail(f"--source {source} is not a directory")

    name = args.name or derive_alias(source)
    if not name:
        fail("could not derive a name from IDENTITY.md; pass --name")
    if not NAME_RE.match(name):
        fail(f"plugin name {name!r} is not lowercase kebab-case (^[a-z][a-z0-9-]*$)")

    include = {s.strip() for s in args.include.split(",") if s.strip()}
    unknown = include - {"agents", "hooks", "mcp"}
    if unknown:
        fail(f"unknown --include component(s): {', '.join(sorted(unknown))}")

    out = (args.out or source / "dist" / "plugin").resolve()
    build(source, name, args.version, out, include)
    return 0


if __name__ == "__main__":
    sys.exit(main())
