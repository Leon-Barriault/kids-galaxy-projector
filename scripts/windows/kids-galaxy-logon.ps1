# Start the galaxy after a Windows sign-in.
# The sign-in task runs this. It is safe to run again.
#Requires -Version 5.1

[CmdletBinding()]
param(
    [string]$Distro = '',
    [string]$User = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-common.ps1')
$Distro = Get-KidsGalaxyDefaultDistro -Requested $Distro
$User = Get-KidsGalaxyDefaultUser -Requested $User -DistroName $Distro

# First, so the PC stays awake even when a later step fails.
& powercfg.exe /change standby-timeout-ac 0 | Out-Null
& powercfg.exe /change monitor-timeout-ac 0 | Out-Null

Write-Output "Starting $Distro and the galaxy program."
& wsl.exe -d $Distro -u $User -- bash -lc 'cd "$HOME/kids-galaxy-projector" && bash scripts/wsl_bringup.sh'
$bringUp = $LASTEXITCODE
if ($bringUp -ne 0) {
    # Go on. The tablet door does not depend on it, and a helper often starts the
    # room by hand next.
    Write-Output 'The galaxy program did not start. In Ubuntu, run: bash scripts/setup_room.sh'
}

$wslConfig = Join-Path $env:USERPROFILE '.wslconfig'
$mirrored = $false
if (Test-Path -LiteralPath $wslConfig) {
    $text = Get-Content -LiteralPath $wslConfig -Raw
    if ($text -match '(?im)^\s*networkingMode\s*=\s*mirrored\s*$') {
        $mirrored = $true
    }
}

if ($mirrored) {
    Write-Output 'Mirrored mode is on. The tablet door does not need a port forward.'
}
else {
    $proxy = Join-Path $PSScriptRoot 'kids-galaxy-portproxy.ps1'
    & $proxy -Distro $Distro -User $User
}

Write-Output 'The galaxy computer was asked to start. The PC stays awake while plugged in.'
exit $bringUp
