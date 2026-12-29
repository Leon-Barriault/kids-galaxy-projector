# Create the room ID cards for a native Windows install.
# A second run keeps a complete room card. A partial leftover is finished
# or replaced so setup can be run again after a failed first install.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$CertDir = '',
    [string]$OpenSsl = '',
    [string]$ServerIp = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if (-not $CertDir) {
    $CertDir = Join-Path (Get-KidsGalaxyDataRoot) 'certs'
}
if (-not $ServerIp) {
    $ServerIp = Get-KidsGalaxyLanIPv4
}

$dataRootForRepair = Split-Path -Parent $CertDir
if ($dataRootForRepair) {
    & (Join-Path $PSScriptRoot 'kids-galaxy-houston-acl.ps1') -DataRoot $dataRootForRepair -RepairAccess
}

function Get-KidsGalaxyOpenSsl {
    param([string]$Requested)
    if ($Requested -and (Test-Path -LiteralPath $Requested)) {
        return $Requested
    }
    $bundled = Join-Path (Get-KidsGalaxyProgramRoot) 'openssl\openssl.exe'
    if (Test-Path -LiteralPath $bundled) {
        return $bundled
    }
    $fromPath = Get-Command openssl.exe -ErrorAction SilentlyContinue
    if ($fromPath) {
        return $fromPath.Source
    }
    throw 'OpenSSL was not found. The native installer bundles it under the Houston program folder.'
}

function Get-KidsGalaxyOpenSslConfig {
    param([string]$OpenSslPath)
    $beside = Join-Path (Split-Path -Parent $OpenSslPath) 'openssl.cnf'
    if (Test-Path -LiteralPath $beside) {
        return $beside
    }
    $bundled = Join-Path (Get-KidsGalaxyProgramRoot) 'openssl\openssl.cnf'
    if (Test-Path -LiteralPath $bundled) {
        return $bundled
    }
    $packaged = Join-Path $PSScriptRoot '..\..\packaging\windows\openssl.cnf'
    if (Test-Path -LiteralPath $packaged) {
        return (Resolve-Path -LiteralPath $packaged).Path
    }
    throw 'The Houston OpenSSL configuration file is missing.'
}

function Write-KidsGalaxyOpenSslText {
    param(
        [string]$Path,
        [string]$Text
    )
    $utf8 = New-Object System.Text.UTF8Encoding $false
    [System.IO.File]::WriteAllText($Path, $Text, $utf8)
}

function Invoke-KidsGalaxyOpenSsl {
    param(
        [string]$OpenSslPath,
        [string]$ConfigPath,
        [string[]]$Argument
    )
    $argv = @($Argument)
    if ($argv.Count -gt 0 -and ($argv[0] -eq 'req' -or $argv[0] -eq 'ca') -and ($argv -notcontains '-config')) {
        $argv = @($argv[0], '-config', $ConfigPath) + $argv[1..($argv.Count - 1)]
    }
    # OpenSSL writes progress such as "self-signature ok" to stderr.
    # Capture that text without turning a successful call into a Stop error.
    $previous = $ErrorActionPreference
    $previousConf = $env:OPENSSL_CONF
    $ErrorActionPreference = 'Continue'
    $env:OPENSSL_CONF = $ConfigPath
    try {
        $output = & $OpenSslPath @argv 2>&1
        $code = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previous
        if ($null -eq $previousConf) {
            Remove-Item Env:OPENSSL_CONF -ErrorAction SilentlyContinue
        }
        else {
            $env:OPENSSL_CONF = $previousConf
        }
    }
    if ($code -ne 0) {
        $detail = ($output | Out-String).Trim()
        throw "OpenSSL failed: $($argv -join ' ') $detail"
    }
}

function Test-KidsGalaxyRoomCertsReady {
    param([string]$Directory)
    foreach ($name in @(
            'ca.key',
            'ca.crt',
            'enrollment-ca.key',
            'enrollment-ca.crt',
            'server.key',
            'server.crt',
            'server-fullchain.crt',
            'ca.crl',
            'enrollment-ca.crl',
            'ca-root.crl'
        )) {
        if (-not (Test-Path -LiteralPath (Join-Path $Directory $name))) {
            return $false
        }
    }
    return $true
}

function Clear-KidsGalaxyPartialCerts {
    param([string]$Directory)
    if (-not (Test-Path -LiteralPath $Directory)) {
        return
    }
    Get-ChildItem -LiteralPath $Directory -Force | ForEach-Object {
        Remove-Item -LiteralPath $_.FullName -Recurse -Force
    }
}

$caCert = Join-Path $CertDir 'ca.crt'
$caKey = Join-Path $CertDir 'ca.key'
if ((Test-KidsGalaxyRoomCertsReady -Directory $CertDir) -and -not $WhatIfPreference) {
    Write-Output "The room card is already in $CertDir."
    return
}

if ($WhatIfPreference) {
    Write-Output "Would write room certificates to $CertDir for address $ServerIp."
    return
}

if (-not $PSCmdlet.ShouldProcess($CertDir, 'Create room certificates')) {
    exit 0
}

$openssl = Get-KidsGalaxyOpenSsl -Requested $OpenSsl
$opensslCnf = Get-KidsGalaxyOpenSslConfig -OpenSslPath $openssl
New-Item -ItemType Directory -Force -Path $CertDir | Out-Null

$keepRoot = (Test-Path -LiteralPath $caCert) -and (Test-Path -LiteralPath $caKey)
if (-not $keepRoot) {
    Clear-KidsGalaxyPartialCerts -Directory $CertDir
    New-Item -ItemType Directory -Force -Path $CertDir | Out-Null
}

$enrollKey = Join-Path $CertDir 'enrollment-ca.key'
$enrollCsr = Join-Path $CertDir 'enrollment-ca.csr'
$enrollCrt = Join-Path $CertDir 'enrollment-ca.crt'
$enrollExt = Join-Path $CertDir 'enrollment.ext'
$serverKey = Join-Path $CertDir 'server.key'
$serverCsr = Join-Path $CertDir 'server.csr'
$serverCrt = Join-Path $CertDir 'server.crt'
$serverExt = Join-Path $CertDir 'server.ext'
$fullchain = Join-Path $CertDir 'server-fullchain.crt'

if (-not $keepRoot) {
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @('genrsa', '-out', $caKey, '4096')
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @(
        'req', '-x509', '-new', '-nodes', '-key', $caKey, '-sha256', '-days', '825',
        '-out', $caCert, '-subj', '/CN=KidsGalaxy-CA',
        '-addext', 'basicConstraints=critical,CA:TRUE',
        '-addext', 'keyUsage=critical,keyCertSign,cRLSign'
    )
}

if (-not ((Test-Path -LiteralPath $enrollCrt) -and (Test-Path -LiteralPath $enrollKey))) {
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @('genrsa', '-out', $enrollKey, '4096')
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @(
        'req', '-new', '-key', $enrollKey, '-out', $enrollCsr, '-subj', '/CN=KidsGalaxy-Enrollment-CA'
    )
    Write-KidsGalaxyOpenSslText -Path $enrollExt -Text @"
basicConstraints=critical,CA:TRUE,pathlen:0
keyUsage=critical,keyCertSign,cRLSign
extendedKeyUsage=clientAuth
"@
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @(
        'x509', '-req', '-in', $enrollCsr, '-CA', $caCert, '-CAkey', $caKey, '-CAcreateserial',
        '-out', $enrollCrt, '-days', '825', '-sha256', '-extfile', $enrollExt
    )
}

if (-not ((Test-Path -LiteralPath $serverCrt) -and (Test-Path -LiteralPath $serverKey))) {
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @('genrsa', '-out', $serverKey, '2048')
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @(
        'req', '-new', '-key', $serverKey, '-out', $serverCsr, '-subj', '/CN=kids-galaxy.local'
    )
    Write-KidsGalaxyOpenSslText -Path $serverExt -Text @"
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:$ServerIp,DNS:kids-galaxy.local,DNS:galaxy.local,DNS:localhost,IP:127.0.0.1
"@
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @(
        'x509', '-req', '-in', $serverCsr, '-CA', $caCert, '-CAkey', $caKey, '-CAcreateserial',
        '-out', $serverCrt, '-days', '825', '-sha256', '-extfile', $serverExt
    )
}

if (-not (Test-Path -LiteralPath $fullchain)) {
    $serverPem = Get-Content -LiteralPath $serverCrt -Raw
    $caPem = Get-Content -LiteralPath $caCert -Raw
    Set-Content -LiteralPath $fullchain -Value ($serverPem + $caPem) -Encoding ascii
}

function New-KidsGalaxyEmptyCrl {
    param(
        [string]$Name,
        [string]$Certificate,
        [string]$Key,
        [string]$OutFile
    )
    $db = Join-Path $CertDir $Name
    New-Item -ItemType Directory -Force -Path $db | Out-Null
    # OpenSSL on Windows rejects a UTF-16 or CRLF-only index. Keep these files
    # empty or LF-terminated, matching the Linux room scripts.
    Write-KidsGalaxyOpenSslText -Path (Join-Path $db 'index.txt') -Text ''
    Write-KidsGalaxyOpenSslText -Path (Join-Path $db 'index.txt.attr') -Text "unique_subject = no`n"
    Write-KidsGalaxyOpenSslText -Path (Join-Path $db 'serial') -Text "1000`n"
    Write-KidsGalaxyOpenSslText -Path (Join-Path $db 'crlnumber') -Text "1000`n"
    $cnf = Join-Path $db 'openssl.cnf'
    $posix = ($db -replace '\\', '/')
    $certPosix = ($Certificate -replace '\\', '/')
    $keyPosix = ($Key -replace '\\', '/')
    $cnfText = @(
        '[ ca ]'
        'default_ca = room_ca'
        '[ room_ca ]'
        "dir = $posix"
        'database = $dir/index.txt'
        'new_certs_dir = $dir'
        "certificate = $certPosix"
        "private_key = $keyPosix"
        'serial = $dir/serial'
        'crlnumber = $dir/crlnumber'
        'default_crl_days = 800'
        'default_md = sha256'
        'policy = room_policy'
        '[ room_policy ]'
        'commonName = supplied'
    ) -join "`n"
    Write-KidsGalaxyOpenSslText -Path $cnf -Text ($cnfText + "`n")
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -ConfigPath $opensslCnf -Argument @(
        'ca', '-batch', '-config', $cnf, '-gencrl', '-out', $OutFile
    )
}

$enrollCrl = Join-Path $CertDir 'enrollment-ca.crl'
$rootCrl = Join-Path $CertDir 'ca-root.crl'
$combinedCrl = Join-Path $CertDir 'ca.crl'
if (-not (Test-Path -LiteralPath $enrollCrl)) {
    New-KidsGalaxyEmptyCrl -Name 'enrollment-ca-db' -Certificate $enrollCrt -Key $enrollKey -OutFile $enrollCrl
}
if (-not (Test-Path -LiteralPath $rootCrl)) {
    New-KidsGalaxyEmptyCrl -Name 'ca-db' -Certificate $caCert -Key $caKey -OutFile $rootCrl
}
if (-not (Test-Path -LiteralPath $combinedCrl)) {
    $rootText = Get-Content -LiteralPath $rootCrl -Raw
    $enrollText = Get-Content -LiteralPath $enrollCrl -Raw
    Set-Content -LiteralPath $combinedCrl -Value ($rootText + $enrollText) -Encoding ascii
}

foreach ($leftover in @($enrollCsr, $enrollExt, $serverCsr, $serverExt, (Join-Path $CertDir 'ca.srl'))) {
    if (Test-Path -LiteralPath $leftover) {
        Remove-Item -LiteralPath $leftover -Force
    }
}

if (-not (Test-KidsGalaxyRoomCertsReady -Directory $CertDir)) {
    throw "Room certificates are incomplete in $CertDir."
}

Write-Output "Room certificates are in $CertDir."
Write-Output "The address card names $ServerIp, kids-galaxy.local, and galaxy.local."
