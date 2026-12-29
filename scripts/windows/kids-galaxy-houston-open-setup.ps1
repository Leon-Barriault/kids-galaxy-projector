# Open the loopback setup wizard on this computer.
# WebView2 hosts the same page when the runtime and the host are present.
# Otherwise the OS default browser opens the same loopback page.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')
$url = 'http://127.0.0.1:8000/setup'
$logHint = Join-Path (Get-KidsGalaxyDataRoot) 'logs\install.log'

$houstonReady = Wait-KidsGalaxyHealth -Seconds 8
if (-not $houstonReady) {
    Show-KidsGalaxyMessage `
        -English "Houston is not ready on this computer. See $logHint, then run KidsGalaxyServer-Setup.exe again." `
        -French "Houston n'est pas prêt sur cet ordinateur. Consultez $logHint, puis relancez KidsGalaxyServer-Setup.exe."
    exit 1
}

$hostExe = Join-Path (Get-KidsGalaxyProgramRoot) 'host\KidsGalaxySetupHost.exe'
if ((Test-Path -LiteralPath $hostExe) -and (Test-KidsGalaxyWebView2)) {
    Start-Process -FilePath $hostExe
    Write-Output "Opening $url in the setup window"
    exit 0
}

Open-KidsGalaxyDefaultBrowser -Url $url
Write-Output "Opening $url"
