# Open the projector wall on this computer.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/'
$browser = Get-KidsGalaxyBrowser
if (-not $browser) {
    Write-Output "Open a browser and go to $url"
    exit 1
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
Write-Output 'The projector wall is opening.'
