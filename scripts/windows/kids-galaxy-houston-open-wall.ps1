# Open the projector wall on this computer.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/'

if (-not (Wait-KidsGalaxyReady)) {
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
    '--start-fullscreen'
)
# With a projector that extends the desktop, the wall opens there.
Add-Type -AssemblyName System.Windows.Forms
$projector = [System.Windows.Forms.Screen]::AllScreens | Where-Object { -not $_.Primary } | Select-Object -First 1
if ($projector) {
    $switches += "--window-position=$($projector.Bounds.X),$($projector.Bounds.Y)"
}
$switches += $url
Start-Process -FilePath $browser -ArgumentList $switches
Write-Output (Get-KidsGalaxyText -English 'The projector wall is opening.' -French 'Le mur du projecteur s''ouvre.')
