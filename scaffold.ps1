<#
.SYNOPSIS
  Scaffold the agentic framework into a target directory.
.EXAMPLE
  .\scaffold.ps1 -TargetDir C:\work\my-project
  .\scaffold.ps1 -TargetDir C:\work\my-project -Force -Git
  .\scaffold.ps1 -TargetDir C:\work\my-project -Persona persona\PERSONA.md
#>
[CmdletBinding()]
param(
  [Parameter(Mandatory = $true, Position = 0)]
  [string]$TargetDir,
  [switch]$Force,
  [switch]$Git,
  # Persona file to copy to <target>\persona\PERSONA.md; omitted: a
  # placeholder PERSONA.md skeleton is written instead.
  [string]$Persona
)

$ErrorActionPreference = 'Stop'

if ($Persona -and -not (Test-Path $Persona)) {
  Write-Error "persona file not found: $Persona"; exit 1
}

$Src = Join-Path $PSScriptRoot 'boilerplate'
if (-not (Test-Path $Src)) {
  Write-Error "boilerplate/ not found next to this script"; exit 1
}

New-Item -ItemType Directory -Force -Path $TargetDir | Out-Null
$TargetDir = (Resolve-Path $TargetDir).Path

if ((Test-Path (Join-Path $TargetDir 'AGENTS.md')) -and -not $Force) {
  Write-Error "$TargetDir already contains AGENTS.md (use -Force to overwrite framework files)"
  exit 1
}

# Copy preserving structure; -Force overwrites framework files only —
# user content elsewhere in the target is never touched.
Copy-Item -Path (Join-Path $Src '*') -Destination $TargetDir -Recurse -Force

# Persona: copy the supplied file, or write a placeholder skeleton.
$PersonaDir = Join-Path $TargetDir 'persona'
New-Item -ItemType Directory -Force -Path $PersonaDir | Out-Null
if ($Persona) {
  Copy-Item -Path $Persona -Destination (Join-Path $PersonaDir 'PERSONA.md') -Force
} else {
  @"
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
"@ | Set-Content -Path (Join-Path $PersonaDir 'PERSONA.md')
}

if ($Git -and -not (Test-Path (Join-Path $TargetDir '.git'))) {
  git -C $TargetDir init --quiet
  @"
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
"@ | Add-Content -Path (Join-Path $TargetDir '.gitignore')
}

Write-Host "Scaffolded agentic framework into: $TargetDir"
Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. cd `"$TargetDir`"; .\setup.ps1    # one-shot: .venv + deps + eval check (macOS/Linux: ./setup.sh)"
Write-Host "  2. Open your agent runtime:  cortex, cursor, claude, ...  (wiring: docs/RUNTIMES.md)"
Write-Host "  3. Start any task with:    `$pattern-select <describe your task>"
Write-Host "  4. Edit .cortex/hooks/gates.policy.json to fit your risk policy."
Write-Host "  5. Register MCP servers in .cortex/mcp/mcp.json (G2 gate applies)."
Write-Host "Docs: docs/PATTERNS.md, docs/CONCURRENCY.md, docs/HITL.md, docs/A2A-PROTOCOL.md"
