# Open the loopback manager page on this computer.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/manager'
$logHint = Join-Path (Get-KidsGalaxyDataRoot) 'logs\install.log'

$houstonReady = Wait-KidsGalaxyHealth -Seconds 8
if (-not $houstonReady) {
    Show-KidsGalaxyMessage `
        -English "Houston is not ready on this computer. See $logHint, then run KidsGalaxyServer-Setup.exe again." `
        -French "Houston n'est pas prêt sur cet ordinateur. Consultez $logHint, puis relancez KidsGalaxyServer-Setup.exe."
    exit 1
}

Open-KidsGalaxyDefaultBrowser -Url $url
Write-Output "Opening $url"
