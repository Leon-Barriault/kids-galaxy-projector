# Keep room secrets readable by the service and administrators only.
# The app files are no secret, but tablets install them: nobody else may put one there.
# Uploads and logs stay writable. POSIX rooms still use umask and owner-only modes.
# icacls locks the folders. Windows PowerShell 5.1 does not need the
# Security module, which can fail to load on a GitHub runner.
# Folder grants use (OI)(CI). File grants must not, or a later lock can
# leave a child file with an empty ACL.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$DataRoot = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if (-not $DataRoot) {
    $DataRoot = Get-KidsGalaxyDataRoot
}

function Invoke-KidsGalaxyIcacls {
    param(
        [string[]]$Argument,
        [string]$Fail
    )
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $output = & icacls.exe @Argument
        $code = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previous
    }
    if ($output) {
        Write-Output ($output | Out-String)
    }
    if ($code -ne 0) {
        throw "$Fail (icacls exit $code)"
    }
}

function Grant-KidsGalaxySecretAccess {
    param(
        [string]$Path,
        [string]$Identity,
        [switch]$Container
    )
    $rights = if ($Container) { '(OI)(CI)F' } else { 'F' }
    Invoke-KidsGalaxyIcacls -Argument @($Path, '/grant:r', "${Identity}:$rights") -Fail "Could not grant $Identity access to $Path"
}

function Protect-KidsGalaxySecretPath {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }
    if (-not $PSCmdlet.ShouldProcess($Path, 'Restrict secret access')) {
        return
    }
    Invoke-KidsGalaxyIcacls -Argument @($Path, '/inheritance:r', '/T', '/C') -Fail "Could not remove inherited access from $Path"
    $owner = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $identities = @('NT AUTHORITY\SYSTEM', 'BUILTIN\Administrators')
    if ($owner) {
        $identities += $owner
    }
    foreach ($identity in $identities) {
        Grant-KidsGalaxySecretAccess -Path $Path -Identity $identity -Container
    }
    Get-ChildItem -LiteralPath $Path -Force -Recurse | ForEach-Object {
        foreach ($identity in $identities) {
            Grant-KidsGalaxySecretAccess -Path $_.FullName -Identity $identity -Container:$_.PSIsContainer
        }
    }
}

if ($WhatIfPreference) {
    Write-Output "Would keep secrets in $DataRoot readable by SYSTEM and Administrators only."
    exit 0
}

foreach ($name in @('certs', 'state', 'config', 'apps')) {
    Protect-KidsGalaxySecretPath -Path (Join-Path $DataRoot $name)
}

Write-Output 'Room secrets stay with the service account and administrators.'
