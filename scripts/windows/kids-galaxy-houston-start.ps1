# Start Houston and the tablet door, then wait until loopback health answers.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    # From the Start menu or the tray: no window can show the text of this script.
    [switch]$Show
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if ($WhatIfPreference) {
    Write-Output 'Would start KidsGalaxyHouston and KidsGalaxyGateway.'
    Write-Output 'Would wait until http://127.0.0.1:8000/health answers.'
    exit 0
}

if (-not (Request-KidsGalaxyAdministrator -ScriptPath $PSCommandPath -Show:$Show)) {
    exit 0
}

try {
    foreach ($name in @('KidsGalaxyHouston', 'KidsGalaxyGateway')) {
        $service = Get-Service -Name $name -ErrorAction SilentlyContinue
        if (-not $service) {
            throw (Get-KidsGalaxyText -English "$name is not installed." -French "$name n'est pas installé.")
        }
        if ($service.Status -ne 'Running') {
            if ($PSCmdlet.ShouldProcess($name, 'Start service')) {
                Start-Service -Name $name
            }
        }
    }

    $houstonReady = Wait-KidsGalaxyHealth
    if (-not $houstonReady) {
        throw (Get-KidsGalaxyText -English 'Houston did not become healthy on this computer.' -French 'Houston n''est pas devenu prêt sur cet ordinateur.')
    }
}
catch {
    if ($Show) {
        [void](Show-KidsGalaxyBox -Text $_.Exception.Message)
    }
    throw
}

$done = Get-KidsGalaxyText -English 'Kids Galaxy Houston is running.' -French 'Kids Galaxy Houston fonctionne.'
Write-Output $done
if ($Show -and -not (Test-KidsGalaxyTray)) {
    [void](Show-KidsGalaxyBox -Text $done)
}
