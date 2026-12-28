# Stop the tablet door, then Houston, so the wall stream can end cleanly.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if ($WhatIfPreference) {
    Write-Output 'Would stop KidsGalaxyGateway, then KidsGalaxyHouston.'
    Write-Output 'Would wait until the loopback health page is closed.'
    Write-Output 'Would wait until Houston program files are free.'
    exit 0
}

if (-not (Request-KidsGalaxyAdministrator -ScriptPath $PSCommandPath)) {
    exit 0
}

foreach ($name in @('KidsGalaxyGateway', 'KidsGalaxyHouston')) {
    $service = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($service -and $service.Status -ne 'Stopped') {
        if ($PSCmdlet.ShouldProcess($name, 'Stop service')) {
            Stop-Service -Name $name -Force
        }
    }
}

if (-not (Wait-KidsGalaxyStopped)) {
    throw 'Houston is still answering on this computer.'
}

$programRoot = Get-KidsGalaxyProgramRoot
if (-not (Wait-KidsGalaxyProgramIdle -ProgramRoot $programRoot)) {
    Stop-KidsGalaxyProgramProcesses -ProgramRoot $programRoot
    if (-not (Wait-KidsGalaxyProgramIdle -ProgramRoot $programRoot -Seconds 10)) {
        throw 'Houston program files are still in use.'
    }
}

Write-Output 'Kids Galaxy Houston is stopped. The projector stream can close.'
