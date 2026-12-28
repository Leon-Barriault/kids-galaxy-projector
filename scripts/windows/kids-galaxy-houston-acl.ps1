# Keep room secrets readable by the service and administrators only.
# Uploads and logs stay writable. POSIX rooms still use umask and owner-only modes.
# icacls locks the folders. Windows PowerShell 5.1 does not need the
# Security module, which can fail to load on a GitHub runner.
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

function Protect-KidsGalaxySecretPath {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) {
        return
    }
    if (-not $PSCmdlet.ShouldProcess($Path, 'Restrict secret access')) {
        return
    }
    $steps = @(
        @{ Args = @($Path, '/inheritance:r', '/T'); Fail = "Could not remove inherited access from $Path" },
        @{ Args = @($Path, '/grant:r', 'NT AUTHORITY\SYSTEM:(OI)(CI)F', '/T'); Fail = "Could not grant SYSTEM access to $Path" },
        @{ Args = @($Path, '/grant:r', 'BUILTIN\Administrators:(OI)(CI)F', '/T'); Fail = "Could not grant Administrators access to $Path" }
    )
    $owner = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    if ($owner) {
        $steps += @{ Args = @($Path, '/grant:r', "${owner}:(OI)(CI)F", '/T'); Fail = "Could not grant the installing account access to $Path" }
    }
    foreach ($step in $steps) {
        $output = & icacls.exe @($step.Args) 2>&1
        if ($LASTEXITCODE -ne 0) {
            throw "$($step.Fail): $output"
        }
    }
}

if ($WhatIfPreference) {
    Write-Output "Would keep secrets in $DataRoot readable by SYSTEM and Administrators only."
    exit 0
}

foreach ($name in @('certs', 'state', 'config')) {
    Protect-KidsGalaxySecretPath -Path (Join-Path $DataRoot $name)
}

Write-Output 'Room secrets stay with the service account and administrators.'
