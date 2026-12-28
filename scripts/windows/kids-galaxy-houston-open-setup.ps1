# Open the loopback setup wizard on this computer.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/setup'
$browser = Get-KidsGalaxyBrowser
if ($browser) {
    Start-Process -FilePath $browser -ArgumentList @('--new-window', $url)
}
else {
    Start-Process $url
}
Write-Output "Opening $url"
