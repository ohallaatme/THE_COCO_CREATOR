# One-shot setup for this framework instance (Windows).
# macOS / Linux: use setup.sh instead.
#
# Creates an isolated .venv, installs anything listed in requirements.txt,
# then verifies the install by running the evals.
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$py = Get-Command py -ErrorAction SilentlyContinue
if ($py) { $python = "py"; $pyArgs = @("-3") }
else {
  $p = Get-Command python -ErrorAction SilentlyContinue
  if (-not $p) { Write-Error "python not found on PATH"; exit 1 }
  $python = "python"; $pyArgs = @()
}

if (-not (Test-Path ".venv")) {
  & $python @pyArgs -m venv .venv
  Write-Host "[setup] created .venv"
}
$venvPy = ".venv\Scripts\python.exe"

$reqs = (Test-Path "requirements.txt") -and
        (Select-String -Path "requirements.txt" -Pattern '^\s*[^#\s]' -Quiet)
if ($reqs) {
  & $venvPy -m pip install --quiet --upgrade pip
  & $venvPy -m pip install --quiet -r requirements.txt
  Write-Host "[setup] installed requirements.txt into .venv"
} else {
  Write-Host "[setup] no Python dependencies to install (core framework is stdlib-only)"
}

Write-Host "[setup] verifying: evals/run_evals.py"
& $venvPy evals\run_evals.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "[setup] complete. Next:"
Write-Host "  1. Open your agent runtime here (cursor, claude, cortex, ...)."
Write-Host "  2. Paste KICKOFF_PROMPT.md as the first message."
Write-Host "When a task needs the installed deps, run python via .venv\Scripts\python.exe."
