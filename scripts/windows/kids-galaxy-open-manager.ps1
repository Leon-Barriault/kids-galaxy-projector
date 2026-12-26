# Open the manager page on this PC's own screen.
# Safe to run again. It also leaves a shortcut on the desktop.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-common.ps1')

$browser = Get-KidsGalaxyBrowser
if (-not $browser) {
    Write-Output 'Chrome is not installed on Windows.'
    Write-Output 'Open a browser and go to http://127.0.0.1:8000/manager'
    exit 1
}

$arguments = Get-KidsGalaxyManagerArgument
Save-KidsGalaxyShortcut -Name 'Kids Galaxy manager' -Browser $browser -Argument $arguments
Start-Process -FilePath $browser -ArgumentList $arguments
Write-Output 'The manager page is opening on this screen. It asks for its PIN.'
Write-Output 'A shortcut named Kids Galaxy manager is on the desktop.'
