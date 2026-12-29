# Stop the tablet door, then Houston, so the wall stream can end cleanly.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    # From the Start menu or the tray: no window can show the text of this script.
    [switch]$Show,
    # From setup, which replaces the files that the tray and the setup window hold.
    [switch]$CloseWindows
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if ($WhatIfPreference) {
    Write-Output 'Would stop KidsGalaxyGateway, then KidsGalaxyHouston.'
    Write-Output 'Would wait until the loopback health page is closed.'
    Write-Output 'Would wait until Houston program files are free.'
    exit 0
}

if (-not (Request-KidsGalaxyAdministrator -ScriptPath $PSCommandPath -Show:$Show)) {
    exit 0
}

$services = @('KidsGalaxyGateway', 'KidsGalaxyHouston') | Where-Object { Get-Service -Name $_ -ErrorAction SilentlyContinue }

try {
    if ($CloseWindows) {
        Close-KidsGalaxyWindows
        # Windows starts a service that failed again, also while setup replaces its files.
        # Setup installs both services anew at its end.
        $services | ForEach-Object { Set-Service -Name $_ -StartupType Disabled }
    }

    foreach ($name in $services) {
        if ($PSCmdlet.ShouldProcess($name, 'Stop service') -and -not (Stop-KidsGalaxyService -Name $name)) {
            throw (Get-KidsGalaxyText -English "The service $name does not stop." -French "Le service $name ne s'arrête pas.")
        }
    }

    # Another server can answer on the same port. It is not ours to stop.
    if ($services -and -not (Wait-KidsGalaxyStopped) -and (Test-KidsGalaxyOwnServer)) {
        throw (Get-KidsGalaxyText -English 'Houston is still answering on this computer.' -French 'Houston répond encore sur cet ordinateur.')
    }

    $programRoot = Get-KidsGalaxyProgramRoot
    if (-not (Wait-KidsGalaxyProgramIdle -ProgramRoot $programRoot)) {
        Stop-KidsGalaxyProgramProcesses -ProgramRoot $programRoot
        if (-not (Wait-KidsGalaxyProgramIdle -ProgramRoot $programRoot -Seconds 10)) {
            throw (Get-KidsGalaxyText -English 'Houston program files are still in use.' -French 'Les fichiers de Houston sont encore utilisés.')
        }
    }
}
catch {
    $problem = $_
    if ($CloseWindows) {
        # Setup goes no further, so the room keeps starting with Windows.
        $services | ForEach-Object { Set-Service -Name $_ -StartupType Automatic -ErrorAction SilentlyContinue }
    }
    if ($Show) {
        [void](Show-KidsGalaxyBox -Text $problem.Exception.Message)
    }
    throw $problem
}

$done = Get-KidsGalaxyText -English 'Kids Galaxy Houston is stopped. The projector stream can close.' -French 'Kids Galaxy Houston est arrêté. Le flux du projecteur peut se fermer.'
Write-Output $done
if ($Show -and -not (Test-KidsGalaxyTray)) {
    [void](Show-KidsGalaxyBox -Text $done)
}
