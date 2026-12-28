# Show Houston service status and the latest log lines.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

$dataRoot = Get-KidsGalaxyDataRoot
$logDir = Join-Path $dataRoot 'logs'

Write-Output 'Kids Galaxy Houston'
foreach ($name in @('KidsGalaxyHouston', 'KidsGalaxyGateway')) {
    $service = Get-Service -Name $name -ErrorAction SilentlyContinue
    if ($service) {
        Write-Output ("{0}: {1}" -f $name, $service.Status)
    }
    else {
        Write-Output ("{0}: not installed" -f $name)
    }
}

try {
    $health = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 5
    Write-Output ("Health: {0}" -f $health.Content)
}
catch {
    Write-Output 'Health: the server did not answer on this computer.'
}

Write-Output "Logs: $logDir"
if (Test-Path -LiteralPath $logDir) {
    Get-ChildItem -LiteralPath $logDir -File | Sort-Object LastWriteTime -Descending | Select-Object -First 8 | ForEach-Object {
        Write-Output ("  {0}" -f $_.Name)
    }
    Start-Process explorer.exe -ArgumentList $logDir
}
