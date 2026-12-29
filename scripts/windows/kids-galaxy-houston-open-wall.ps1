# Open the projector wall on this computer.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/'
$logHint = Join-Path (Get-KidsGalaxyDataRoot) 'logs\install.log'

$houstonReady = Wait-KidsGalaxyHealth -Seconds 8
if (-not $houstonReady) {
    Show-KidsGalaxyMessage `
        -English "Houston is not ready on this computer. See $logHint, then run KidsGalaxyServer-Setup.exe again." `
        -French "Houston n'est pas prêt sur cet ordinateur. Consultez $logHint, puis relancez KidsGalaxyServer-Setup.exe."
    exit 1
}

$browser = Get-KidsGalaxyBrowser
if (-not $browser) {
    Open-KidsGalaxyDefaultBrowser -Url $url
    Write-Output (Get-KidsGalaxyText -English 'The projector wall is opening.' -French 'Le mur du projecteur s''ouvre.')
    exit 0
}
$wallProfile = Join-Path $env:LOCALAPPDATA 'KidsGalaxyWall'
New-Item -ItemType Directory -Force -Path $wallProfile | Out-Null
$switches = @(
    '--no-first-run',
    '--no-default-browser-check',
    '--hide-crash-restore-bubble',
    '--autoplay-policy=no-user-gesture-required',
    "--user-data-dir=`"$wallProfile`"",
    '--new-window',
    '--start-fullscreen',
    $url
)
Start-Process -FilePath $browser -ArgumentList $switches
Write-Output (Get-KidsGalaxyText -English 'The projector wall is opening.' -French 'Le mur du projecteur s''ouvre.')
