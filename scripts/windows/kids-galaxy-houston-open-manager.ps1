# Open the loopback manager page on this computer.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/manager'

if (-not (Wait-KidsGalaxyReady)) {
    exit 1
}

Open-KidsGalaxyDefaultBrowser -Url $url
Write-Output "Opening $url"
