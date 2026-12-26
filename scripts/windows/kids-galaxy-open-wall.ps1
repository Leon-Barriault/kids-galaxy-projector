# Open the wall page in Chrome on Windows.
# Safe to run again. It also leaves two shortcuts on the desktop: the wall and
# the manager page.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-common.ps1')
$Url = 'http://127.0.0.1:8000/'

$browser = Get-KidsGalaxyBrowser
if (-not $browser) {
    Write-Output 'Chrome is not installed on Windows.'
    Write-Output "Open a browser and go to $Url"
    exit 1
}
$name = 'Chrome'
$kiosk = @('--kiosk')
if ($browser -like '*msedge.exe') {
    $name = 'Microsoft Edge'
    $kiosk += '--edge-kiosk-type=fullscreen'
}

$wallProfile = Join-Path $env:LOCALAPPDATA 'KidsGalaxyWall'
New-Item -ItemType Directory -Force -Path $wallProfile | Out-Null

# Nothing may cover the sky: no welcome page, no "make this your browser", and no
# "restore pages?" after somebody pulled the plug.
$switches = @(
    '--no-first-run',
    '--no-default-browser-check',
    '--hide-crash-restore-bubble',
    '--autoplay-policy=no-user-gesture-required',
    "--user-data-dir=`"$wallProfile`"",
    $Url
)

Save-KidsGalaxyShortcut -Name 'Kids Galaxy wall' -Browser $browser -Argument ($kiosk + $switches)
# Next to it, the page for the adult. It asks for a PIN.
Save-KidsGalaxyShortcut -Name 'Kids Galaxy manager' -Browser $browser -Argument (Get-KidsGalaxyManagerArgument)

Start-Process -FilePath $browser -ArgumentList (@('--new-window', '--start-fullscreen') + $switches)
Write-Output "$name is opening the wall page."
Write-Output 'The desktop has two shortcuts: Kids Galaxy wall and Kids Galaxy manager.'
