# Finish a native Houston install: data folders, certificates, services, firewall.
# Upgrade keeps %ProgramData%\KidsGalaxy. Uninstall is a separate script.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$ProgramRoot = '',
    [string]$DataRoot = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if (-not $ProgramRoot) {
    $ProgramRoot = Get-KidsGalaxyProgramRoot
}
if (-not $DataRoot) {
    $DataRoot = Get-KidsGalaxyDataRoot
}

$uploadDir = Join-Path $DataRoot 'uploads'
$stateDir = Join-Path $DataRoot 'state'
$certDir = Join-Path $DataRoot 'certs'
$appsDir = Join-Path $DataRoot 'apps'
$logDir = Join-Path $DataRoot 'logs'
$configDir = Join-Path $DataRoot 'config'
$pythonDir = Join-Path $ProgramRoot 'python'
$houstonDir = Join-Path $ProgramRoot 'houston'
$nginxPrefix = Join-Path $ProgramRoot 'nginx'
$opensslDir = Join-Path $ProgramRoot 'openssl'
$serviceDir = Join-Path $ProgramRoot 'service'
$pythonExe = Join-Path $pythonDir 'python.exe'
$nginxExe = Join-Path $nginxPrefix 'nginx.exe'
$opensslExe = Join-Path $opensslDir 'openssl.exe'

function ConvertTo-KidsGalaxyXmlPath {
    param([string]$Path)
    return ($Path -replace '\\', '/')
}

function Write-KidsGalaxyServiceXml {
    param(
        [string]$Template,
        [string]$Destination
    )
    $text = Get-Content -LiteralPath $Template -Raw
    $replacements = @{
        '@@PYTHON@@'         = $pythonExe
        '@@PYTHON_DIR@@'     = $pythonDir
        '@@HOUSTON_DIR@@'    = $houstonDir
        '@@UPLOAD_DIR@@'     = $uploadDir
        '@@STATE_DIR@@'      = $stateDir
        '@@STATIC_DIR@@'     = (Join-Path $houstonDir 'static')
        '@@CERT_DIR@@'       = $certDir
        '@@APPS_DIR@@'       = $appsDir
        '@@LOG_DIR@@'        = $logDir
        '@@OPENSSL_DIR@@'    = $opensslDir
        '@@NGINX_EXE@@'      = $nginxExe
        '@@NGINX_PREFIX@@'   = $nginxPrefix
    }
    foreach ($key in $replacements.Keys) {
        $text = $text.Replace($key, $replacements[$key])
    }
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [System.IO.File]::WriteAllText($Destination, $text, $utf8)
}

function Invoke-KidsGalaxyWinSw {
    param(
        [string]$ServiceExe,
        [string]$Action
    )
    if (-not (Test-Path -LiteralPath $ServiceExe)) {
        throw "WinSW was not found at $ServiceExe"
    }
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $output = & $ServiceExe $Action 2>&1
        $code = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previous
    }
    if ($output) {
        Write-Output ($output | Out-String)
    }
    if ($code -ne 0) {
        throw "WinSW $Action failed for $ServiceExe with exit code $code"
    }
}

function Write-KidsGalaxyNginxConf {
    $template = Join-Path $ProgramRoot 'nginx-kids-galaxy.conf'
    if (-not (Test-Path -LiteralPath $template)) {
        $template = Join-Path $PSScriptRoot '..\..\packaging\windows\nginx-kids-galaxy.conf'
    }
    $confDir = Join-Path $nginxPrefix 'conf'
    New-Item -ItemType Directory -Force -Path $confDir | Out-Null
    $text = Get-Content -LiteralPath $template -Raw
    $text = $text.Replace('@@CERT_DIR@@', (ConvertTo-KidsGalaxyXmlPath $certDir))
    $text = $text.Replace('@@LOG_DIR@@', (ConvertTo-KidsGalaxyXmlPath $logDir))
    Set-Content -LiteralPath (Join-Path $confDir 'kids-galaxy.conf') -Value $text -Encoding ascii
}

function Stop-KidsGalaxyServiceIfPresent {
    param([string]$Name)
    $service = Get-Service -Name $Name -ErrorAction SilentlyContinue
    if ($service -and $service.Status -ne 'Stopped') {
        Stop-Service -Name $Name -Force -ErrorAction SilentlyContinue
    }
}

if ($WhatIfPreference) {
    Write-Output "Would keep room data in $DataRoot."
    Write-Output "Would install services from $ProgramRoot."
    Write-Output 'Would add Private firewall rules for ports 8443 and 5353.'
    exit 0
}

if (-not (Test-KidsGalaxyAdministrator)) {
    throw 'The native Houston installer needs an administrator window.'
}

foreach ($folder in @($DataRoot, $logDir)) {
    if ($PSCmdlet.ShouldProcess($folder, 'Create data folder')) {
        New-Item -ItemType Directory -Force -Path $folder | Out-Null
    }
}

$installLog = Join-Path $logDir 'install.log'
# Setup shows this sentence when it stops. The log keeps everything else.
$problemFile = Join-Path $logDir 'setup-problem.txt'
Remove-Item -LiteralPath $problemFile -Force -ErrorAction SilentlyContinue
Start-Transcript -LiteralPath $installLog -Force | Out-Null
try {
    $acl = Join-Path $PSScriptRoot 'kids-galaxy-houston-acl.ps1'
    & $acl -DataRoot $DataRoot -RepairAccess

    foreach ($folder in @($DataRoot, $uploadDir, $stateDir, $certDir, $appsDir, $logDir, $configDir)) {
        if ($PSCmdlet.ShouldProcess($folder, 'Create data folder')) {
            New-Item -ItemType Directory -Force -Path $folder | Out-Null
        }
    }

    Stop-KidsGalaxyServiceIfPresent -Name 'KidsGalaxyGateway'
    Stop-KidsGalaxyServiceIfPresent -Name 'KidsGalaxyHouston'

    # The apps of this version, for the QR code. Other files in that folder stay.
    Get-ChildItem -LiteralPath (Join-Path $ProgramRoot 'apps') -Filter '*.apk' |
        Copy-Item -Destination $appsDir -Force

    $certs = Join-Path $PSScriptRoot 'kids-galaxy-houston-certs.ps1'
    & $certs -CertDir $certDir -OpenSsl $opensslExe
    foreach ($name in @(
            'ca.crt',
            'ca.key',
            'enrollment-ca.crt',
            'enrollment-ca.key',
            'server.crt',
            'server.key',
            'server-fullchain.crt',
            'ca.crl'
        )) {
        if (-not (Test-Path -LiteralPath (Join-Path $certDir $name))) {
            throw (Get-KidsGalaxyText `
                    -English "The room cards were not created. Missing $name." `
                    -French "Les cartes de la salle n'ont pas été créées. Il manque $name.")
        }
    }

    & $acl -DataRoot $DataRoot

    Write-KidsGalaxyNginxConf

    $houstonXml = Join-Path $serviceDir 'KidsGalaxyHouston.xml'
    $gatewayXml = Join-Path $serviceDir 'KidsGalaxyGateway.xml'
    Write-KidsGalaxyServiceXml -Template (Join-Path $ProgramRoot 'KidsGalaxyHouston.xml') -Destination $houstonXml
    Write-KidsGalaxyServiceXml -Template (Join-Path $ProgramRoot 'KidsGalaxyGateway.xml') -Destination $gatewayXml

    $houstonSvc = Join-Path $serviceDir 'KidsGalaxyHouston.exe'
    $gatewaySvc = Join-Path $serviceDir 'KidsGalaxyGateway.exe'

    Push-Location -LiteralPath $serviceDir
    try {
        if (Get-Service -Name 'KidsGalaxyHouston' -ErrorAction SilentlyContinue) {
            Invoke-KidsGalaxyWinSw -ServiceExe $houstonSvc -Action 'uninstall'
        }
        if (Get-Service -Name 'KidsGalaxyGateway' -ErrorAction SilentlyContinue) {
            Invoke-KidsGalaxyWinSw -ServiceExe $gatewaySvc -Action 'uninstall'
        }
        foreach ($name in @('KidsGalaxyHouston', 'KidsGalaxyGateway')) {
            if (-not (Wait-KidsGalaxyServiceGone -Name $name)) {
                throw (Get-KidsGalaxyText `
                        -English "Windows still holds the old service $name. Restart this computer, then run setup again." `
                        -French "Windows retient encore l'ancien service $name. Redémarrez cet ordinateur, puis relancez l'installation.")
            }
        }

        Invoke-KidsGalaxyWinSw -ServiceExe $houstonSvc -Action 'install'
        Invoke-KidsGalaxyWinSw -ServiceExe $gatewaySvc -Action 'install'
        Stop-KidsGalaxyProgramProcesses -ProgramRoot $ProgramRoot
    }
    finally {
        Pop-Location
    }

    $holder = Get-KidsGalaxyPortHolder
    if ($holder) {
        throw (Get-KidsGalaxyPortText -Holder $holder)
    }

    Start-Service -Name 'KidsGalaxyHouston'
    $houstonReady = Wait-KidsGalaxyHealth
    if (-not $houstonReady) {
        throw (Get-KidsGalaxyText `
                -English 'Houston did not become healthy on this computer.' `
                -French 'Houston n''est pas devenu prêt sur cet ordinateur.')
    }
    # Ubuntu on this computer can hold the port without a word to Windows.
    if (-not (Test-KidsGalaxyOwnServer -ProgramRoot $ProgramRoot)) {
        throw (Get-KidsGalaxyPortText -Holder ([pscustomobject]@{ Port = 8000; Program = 'Ubuntu' }))
    }

    $gatewayStarted = $false
    foreach ($attempt in 1..3) {
        try {
            Start-Service -Name 'KidsGalaxyGateway'
            $gatewayStarted = $true
            break
        }
        catch {
            Write-Output "The tablet door did not start on attempt $attempt."
            Start-Sleep -Seconds 2
        }
    }
    if (-not $gatewayStarted) {
        $nginxError = Join-Path $logDir 'nginx-error.log'
        if (Test-Path -LiteralPath $nginxError) {
            Get-Content -LiteralPath $nginxError -Tail 40 | ForEach-Object { Write-Output $_ }
        }
        throw (Get-KidsGalaxyText -English 'The tablet door did not start.' -French 'La porte des tablettes n''a pas démarré.')
    }

    $firewall = Join-Path $PSScriptRoot 'kids-galaxy-houston-firewall.ps1'
    & $firewall

    foreach ($name in @('KidsGalaxyHouston', 'KidsGalaxyGateway')) {
        & sc.exe failure $name reset= 3600 actions= restart/5000/restart/5000/restart/5000 | Out-Null
    }

    Write-Output 'Kids Galaxy Houston is installed.'
    Write-Output 'Open http://127.0.0.1:8000/setup on this computer to finish the room.'
}
catch {
    $reason = $_.Exception.Message
    Write-Output $reason
    [System.IO.File]::WriteAllText($problemFile, $reason, (New-Object System.Text.UTF8Encoding $false))
    throw
}
finally {
    Stop-Transcript | Out-Null
}
