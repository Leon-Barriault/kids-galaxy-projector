# Open the loopback setup wizard on this computer.
# WebView2 hosts the same page when the runtime and the host are present.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/setup'
$hostExe = Join-Path (Get-KidsGalaxyProgramRoot) 'host\KidsGalaxySetupHost.exe'
if ((Test-Path -LiteralPath $hostExe) -and (Test-KidsGalaxyWebView2)) {
    Start-Process -FilePath $hostExe
    Write-Output "Opening $url in the setup window"
    exit 0
}

$browser = Get-KidsGalaxyBrowser
if ($browser) {
    if ($browser -like '*msedge.exe') {
        Start-Process -FilePath $browser -ArgumentList @("--app=$url")
    }
    else {
        Start-Process -FilePath $browser -ArgumentList @('--new-window', $url)
    }
}
else {
    Start-Process $url
}
Write-Output "Opening $url"
