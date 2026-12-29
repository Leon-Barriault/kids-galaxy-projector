# Open the 15-minute pairing window on a native Windows room.
# After a manager tablet exists, this needs administrator approval.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if ($WhatIfPreference) {
    Write-Output 'Would ask for administrator approval, then open pairing for 15 minutes.'
    Write-Output 'Would show the setup code and open the setup wizard.'
    exit 0
}

if (-not (Request-KidsGalaxyAdministrator -ScriptPath $PSCommandPath)) {
    exit 0
}

$python = Join-Path (Get-KidsGalaxyProgramRoot) 'python\python.exe'
$houston = Join-Path (Get-KidsGalaxyProgramRoot) 'houston'
$state = Join-Path (Get-KidsGalaxyDataRoot) 'state'
if (-not (Test-Path -LiteralPath $python)) {
    Show-KidsGalaxyMessage `
        -English 'Houston is not installed on this computer.' `
        -French "Houston n'est pas installé sur cet ordinateur."
    exit 1
}

$env:PYTHONPATH = $houston
$code = & $python -c @"
from datetime import UTC, datetime, timedelta
from pathlib import Path
from app.infrastructure.enrollment_store import JsonEnrollmentStore

store = JsonEnrollmentStore(Path(r'$state'))
store.unlock_setup((datetime.now(UTC) + timedelta(minutes=15)).timestamp())
print(store.setup_code())
"@
if ($LASTEXITCODE -ne 0 -or -not $code) {
    Show-KidsGalaxyMessage `
        -English 'Pairing could not be opened. See the Houston logs, then try again.' `
        -French "L'association n'a pas pu s'ouvrir. Consultez les journaux Houston, puis réessayez."
    exit 1
}

$shown = ($code | Select-Object -Last 1).ToString().Trim()
Show-KidsGalaxyMessage `
    -English "The setup page is unlocked for 15 minutes.`nEnter this setup code on that page: $shown" `
    -French "La page de préparation est ouverte pendant 15 minutes.`nTapez ce code de préparation sur cette page : $shown"
& (Join-Path $PSScriptRoot 'kids-galaxy-houston-open-setup.ps1')
