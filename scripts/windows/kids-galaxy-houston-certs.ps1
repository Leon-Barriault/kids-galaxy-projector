# Create the room ID cards for a native Windows install.
# A second run keeps the existing room card.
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

function Invoke-KidsGalaxyOpenSsl {
    param(
        [string]$OpenSslPath,
        [string[]]$Argument
    )
    & $OpenSslPath @Argument
    if ($LASTEXITCODE -ne 0) {
        throw "OpenSSL failed: $($Argument -join ' ')"
    }
}

$caCert = Join-Path $CertDir 'ca.crt'
if ((Test-Path -LiteralPath $caCert) -and -not $WhatIfPreference) {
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
New-Item -ItemType Directory -Force -Path $CertDir | Out-Null

$caKey = Join-Path $CertDir 'ca.key'
$enrollKey = Join-Path $CertDir 'enrollment-ca.key'
$enrollCsr = Join-Path $CertDir 'enrollment-ca.csr'
$enrollCrt = Join-Path $CertDir 'enrollment-ca.crt'
$enrollExt = Join-Path $CertDir 'enrollment.ext'
$serverKey = Join-Path $CertDir 'server.key'
$serverCsr = Join-Path $CertDir 'server.csr'
$serverCrt = Join-Path $CertDir 'server.crt'
$serverExt = Join-Path $CertDir 'server.ext'
$fullchain = Join-Path $CertDir 'server-fullchain.crt'

Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @('genrsa', '-out', $caKey, '4096')
Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @(
    'req', '-x509', '-new', '-nodes', '-key', $caKey, '-sha256', '-days', '825',
    '-out', $caCert, '-subj', '/CN=KidsGalaxy-CA',
    '-addext', 'basicConstraints=critical,CA:TRUE',
    '-addext', 'keyUsage=critical,keyCertSign,cRLSign'
)

Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @('genrsa', '-out', $enrollKey, '4096')
Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @(
    'req', '-new', '-key', $enrollKey, '-out', $enrollCsr, '-subj', '/CN=KidsGalaxy-Enrollment-CA'
)
@(
    'basicConstraints=critical,CA:TRUE,pathlen:0'
    'keyUsage=critical,keyCertSign,cRLSign'
    'extendedKeyUsage=clientAuth'
) | Set-Content -LiteralPath $enrollExt -Encoding ascii
Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @(
    'x509', '-req', '-in', $enrollCsr, '-CA', $caCert, '-CAkey', $caKey, '-CAcreateserial',
    '-out', $enrollCrt, '-days', '825', '-sha256', '-extfile', $enrollExt
)

Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @('genrsa', '-out', $serverKey, '2048')
Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @(
    'req', '-new', '-key', $serverKey, '-out', $serverCsr, '-subj', '/CN=kids-galaxy.local'
)
@(
    'basicConstraints=critical,CA:FALSE'
    'keyUsage=critical,digitalSignature,keyEncipherment'
    'extendedKeyUsage=serverAuth'
    "subjectAltName=IP:$ServerIp,DNS:kids-galaxy.local,DNS:galaxy.local,DNS:localhost,IP:127.0.0.1"
) | Set-Content -LiteralPath $serverExt -Encoding ascii
Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @(
    'x509', '-req', '-in', $serverCsr, '-CA', $caCert, '-CAkey', $caKey, '-CAcreateserial',
    '-out', $serverCrt, '-days', '825', '-sha256', '-extfile', $serverExt
)

$serverPem = Get-Content -LiteralPath $serverCrt -Raw
$caPem = Get-Content -LiteralPath $caCert -Raw
Set-Content -LiteralPath $fullchain -Value ($serverPem + $caPem) -Encoding ascii

function New-KidsGalaxyEmptyCrl {
    param(
        [string]$Name,
        [string]$Certificate,
        [string]$Key,
        [string]$OutFile
    )
    $db = Join-Path $CertDir $Name
    New-Item -ItemType Directory -Force -Path $db | Out-Null
    Set-Content -LiteralPath (Join-Path $db 'index.txt') -Value '' -Encoding ascii
    Set-Content -LiteralPath (Join-Path $db 'index.txt.attr') -Value 'unique_subject = no' -Encoding ascii
    Set-Content -LiteralPath (Join-Path $db 'serial') -Value '1000' -Encoding ascii
    Set-Content -LiteralPath (Join-Path $db 'crlnumber') -Value '1000' -Encoding ascii
    $cnf = Join-Path $db 'openssl.cnf'
    $posix = ($db -replace '\\', '/')
    $certPosix = ($Certificate -replace '\\', '/')
    $keyPosix = ($Key -replace '\\', '/')
    @(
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
    ) | Set-Content -LiteralPath $cnf -Encoding ascii
    Invoke-KidsGalaxyOpenSsl -OpenSslPath $openssl -Argument @(
        'ca', '-batch', '-config', $cnf, '-gencrl', '-out', $OutFile
    )
}

$enrollCrl = Join-Path $CertDir 'enrollment-ca.crl'
$rootCrl = Join-Path $CertDir 'ca-root.crl'
$combinedCrl = Join-Path $CertDir 'ca.crl'
New-KidsGalaxyEmptyCrl -Name 'enrollment-ca-db' -Certificate $enrollCrt -Key $enrollKey -OutFile $enrollCrl
New-KidsGalaxyEmptyCrl -Name 'ca-db' -Certificate $caCert -Key $caKey -OutFile $rootCrl
$rootText = Get-Content -LiteralPath $rootCrl -Raw
$enrollText = Get-Content -LiteralPath $enrollCrl -Raw
Set-Content -LiteralPath $combinedCrl -Value ($rootText + $enrollText) -Encoding ascii

foreach ($leftover in @($enrollCsr, $enrollExt, $serverCsr, $serverExt, (Join-Path $CertDir 'ca.srl'))) {
    if (Test-Path -LiteralPath $leftover) {
        Remove-Item -LiteralPath $leftover -Force
    }
}

Write-Output "Room certificates are in $CertDir."
Write-Output "The address card names $ServerIp, kids-galaxy.local, and galaxy.local."
