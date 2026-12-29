# Stop and remove the native Houston services and Private firewall rules.
# Room data in %ProgramData%\KidsGalaxy stays, so planets and cards survive.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$ProgramRoot = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if (-not $ProgramRoot) {
    $ProgramRoot = Get-KidsGalaxyProgramRoot
}

if ($WhatIfPreference) {
    Write-Output 'Would stop and remove KidsGalaxyGateway and KidsGalaxyHouston.'
    Write-Output 'Would remove the Private firewall rules.'
    Write-Output 'Would keep room data in ProgramData.'
    exit 0
}

# Their files go away, and the tray would try to start what is not there any more.
Close-KidsGalaxyWindows

$serviceDir = Join-Path $ProgramRoot 'service'
$gatewaySvc = Join-Path $serviceDir 'KidsGalaxyGateway.exe'
$houstonSvc = Join-Path $serviceDir 'KidsGalaxyHouston.exe'

foreach ($name in @('KidsGalaxyGateway', 'KidsGalaxyHouston')) {
    $service = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($service -and $service.Status -ne 'Stopped') {
        if ($PSCmdlet.ShouldProcess($name, 'Stop service')) {
            Stop-Service -Name $name -Force -ErrorAction SilentlyContinue
        }
    }
}

if ((Test-Path -LiteralPath $gatewaySvc) -and $PSCmdlet.ShouldProcess('KidsGalaxyGateway', 'Uninstall service')) {
    & $gatewaySvc uninstall
}
if ((Test-Path -LiteralPath $houstonSvc) -and $PSCmdlet.ShouldProcess('KidsGalaxyHouston', 'Uninstall service')) {
    & $houstonSvc uninstall
}
foreach ($name in @('KidsGalaxyGateway', 'KidsGalaxyHouston')) {
    if (-not (Wait-KidsGalaxyServiceGone -Name $name)) {
        Write-Warning "Windows still holds the service $name. It is gone after a restart of this computer."
    }
}

$firewall = Join-Path $PSScriptRoot 'kids-galaxy-houston-firewall.ps1'
& $firewall -Remove

Write-Output 'The Houston services and Private firewall rules are gone.'
Write-Output 'Room data is still in ProgramData\KidsGalaxy.'
