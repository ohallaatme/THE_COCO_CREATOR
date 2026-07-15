<#
.SYNOPSIS
  Start wizard: scaffold a NEW framework instance (persona, identity, themed
  dashboard) by prompting for instance info - or fully non-interactively.
.EXAMPLE
  .\start.ps1 C:\work\my-instance
  .\start.ps1 C:\work\my-instance --name THE_SCHOLAR --alias Newton --yes
#>
[CmdletBinding()]
param(
  [Parameter(ValueFromRemainingArguments = $true)]
  [string[]]$WizardArgs
)

$ErrorActionPreference = 'Stop'

$Wizard = Join-Path $PSScriptRoot 'tools/start_wizard.py'

$Python = $null
$Prefix = @()
foreach ($Candidate in @('python3', 'python')) {
  if (Get-Command $Candidate -ErrorAction SilentlyContinue) {
    $Python = $Candidate
    break
  }
}
if (-not $Python) {
  if (Get-Command 'py' -ErrorAction SilentlyContinue) {
    $Python = 'py'
    $Prefix = @('-3')
  } else {
    Write-Error 'python3 is required but was not found (tried python3, python, py -3)'
    exit 1
  }
}

& $Python @Prefix $Wizard @WizardArgs
exit $LASTEXITCODE
