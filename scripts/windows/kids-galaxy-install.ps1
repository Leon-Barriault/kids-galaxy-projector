# One command to install or refresh a galaxy room from Windows.
# Run from the project folder. Safe to run again.
#   powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-install.ps1
#   powershell -ExecutionPolicy Bypass -File scripts/windows/kids-galaxy-install.ps1 -DryRun
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch]$DryRun,
    [switch]$Pull,
    [switch]$Build,
    [string]$Distro = ''
)

$ErrorActionPreference = 'Stop'

function Get-InstallDistro {
    param([string]$Wanted)
    if ($Wanted) {
        return $Wanted
    }
    $listed = & wsl.exe -l -q 2>$null
    if (-not $listed) {
        throw 'Ubuntu inside Windows was not found. Install WSL and Ubuntu first.'
    }
    $names = @($listed | ForEach-Object { ($_ -replace "`0", '').Trim() } | Where-Object { $_ })
    if ($names -contains 'Ubuntu') {
        return 'Ubuntu'
    }
    return $names[0]
}

$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$linuxRoot = $projectRoot
if ($projectRoot -match '^[A-Za-z]:') {
    $drive = $projectRoot.Substring(0, 1).ToLowerInvariant()
    $rest = $projectRoot.Substring(2) -replace '\\', '/'
    $linuxRoot = "/mnt/$drive$rest"
}

$dry = $DryRun -or $WhatIfPreference
Write-Output 'Kids Galaxy Windows installer'
if ($dry) {
    Write-Output 'Dry run. Nothing on this computer will change.'
}

$firewall = Join-Path $PSScriptRoot 'kids-galaxy-firewall.ps1'
if (Test-Path -LiteralPath $firewall) {
    Write-Output 'Plan: open the Windows firewall for ports 8443 and 5353 when this window is elevated.'
    if (-not $dry) {
        $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
        $principal = New-Object Security.Principal.WindowsPrincipal($identity)
        if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
            & $firewall
        }
        else {
            Write-Output 'This window is not elevated. After Ubuntu finishes, run kids-galaxy-firewall.ps1 as administrator.'
        }
    }
}

$linuxArgs = @('bash', "$linuxRoot/scripts/install_room.sh")
if ($dry) {
    $linuxArgs += '--dry-run'
}
if ($Pull -and -not $Build) {
    $linuxArgs += '--pull'
}
if ($Build) {
    $linuxArgs += '--build'
}

$wsl = Get-Command wsl.exe -ErrorAction SilentlyContinue
if ($dry) {
    Write-Output 'Plan: run the Linux installer inside Ubuntu on WSL.'
    Write-Output ("Would run: wsl.exe -- " + ($linuxArgs -join ' '))
    if (-not $wsl) {
        Write-Output 'WSL is not installed on this computer. Dry run stops here.'
        exit 0
    }
    try {
        $distroName = Get-InstallDistro -Wanted $Distro
    }
    catch {
        Write-Output $_.Exception.Message
        Write-Output 'Dry run finished without a WSL distro.'
        exit 0
    }
    Write-Output "Would use distro $distroName."
    Write-Output 'Dry run finished.'
    exit 0
}

if (-not $wsl) {
    throw 'Ubuntu inside Windows was not found. Install WSL and Ubuntu first.'
}
$distroName = Get-InstallDistro -Wanted $Distro
Write-Output "Plan: run the Linux installer inside $distroName."

& wsl.exe -d $distroName -- @linuxArgs
if ($LASTEXITCODE -ne 0) {
    throw "The Linux installer failed with exit code $LASTEXITCODE"
}
Write-Output 'The Windows installer finished.'
