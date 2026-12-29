# Open the loopback setup wizard on this computer.
# WebView2 hosts the same page when the runtime and the host are present.
# Otherwise the OS default browser opens the same loopback page.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/setup'

if (-not (Wait-KidsGalaxyReady)) {
    exit 1
}

$hostExe = Join-Path (Get-KidsGalaxyProgramRoot) 'host\KidsGalaxySetupHost.exe'
if ((Test-Path -LiteralPath $hostExe) -and (Test-KidsGalaxyWebView2)) {
    Start-KidsGalaxyAsPerson -Target $hostExe
    Write-Output "Opening $url in the setup window"
    exit 0
}

Open-KidsGalaxyDefaultBrowser -Url $url
Write-Output "Opening $url"
