# Start Houston and the tablet door, then wait until loopback health answers.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if ($WhatIfPreference) {
    Write-Output 'Would start KidsGalaxyHouston and KidsGalaxyGateway.'
    Write-Output 'Would wait until http://127.0.0.1:8000/health answers.'
    exit 0
}

if (-not (Request-KidsGalaxyAdministrator -ScriptPath $PSCommandPath)) {
    exit 0
}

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

Write-Output (Get-KidsGalaxyText -English 'Kids Galaxy Houston is running.' -French 'Kids Galaxy Houston fonctionne.')
