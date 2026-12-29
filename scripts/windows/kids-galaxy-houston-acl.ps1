# Keep room secrets readable by the service and administrators only.
# The app files are no secret, but tablets install them: nobody else may put one there.
# Uploads and logs stay writable. POSIX rooms still use umask and owner-only modes.
# icacls locks the folders. Windows PowerShell 5.1 does not need the
# Security module, which can fail to load on a GitHub runner.
# Folder grants use (OI)(CI). File grants must not, or a later lock can
# leave a child file with an empty ACL.
# Well-known SIDs stay the same on French Windows. English account names
# do not resolve there (icacls exit 1332).
# Grant SIDs before removing inheritance, so a failed grant cannot leave a
# folder that nobody can open. A leftover empty DACL is repaired by taking
# ownership for Administrators, then applying the SID ACL again.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$DataRoot = '',
    [switch]$RepairAccess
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

function Get-KidsGalaxySecretIdentities {
    $identities = @(
        '*S-1-5-18',
        '*S-1-5-32-544'
    )
    $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
    if ($sid -and $sid.Value) {
        $identities += ('*' + $sid.Value)
    }
    return $identities
}

function Initialize-KidsGalaxySecurityApi {
    if ('KidsGalaxySecurityApi' -as [type]) {
        return
    }
    Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class KidsGalaxySecurityApi {
    [DllImport("advapi32.dll", SetLastError = true)]
    public static extern bool OpenProcessToken(IntPtr ProcessHandle, uint DesiredAccess, out IntPtr TokenHandle);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    public static extern bool LookupPrivilegeValue(string lpSystemName, string lpName, out LUID lpLuid);
    [DllImport("advapi32.dll", SetLastError = true)]
    public static extern bool AdjustTokenPrivileges(IntPtr TokenHandle, bool DisableAllPrivileges, ref TOKEN_PRIVILEGES NewState, uint BufferLength, IntPtr PreviousState, IntPtr ReturnLength);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern bool ConvertStringSidToSid(string StringSid, out IntPtr Sid);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode)]
    public static extern uint SetNamedSecurityInfo(string pObjectName, int ObjectType, uint SecurityInfo, IntPtr psidOwner, IntPtr psidGroup, IntPtr pDacl, IntPtr pSacl);
    [DllImport("kernel32.dll")]
    public static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", SetLastError = true)]
    public static extern bool CloseHandle(IntPtr Handle);
    [DllImport("kernel32.dll")]
    public static extern IntPtr LocalFree(IntPtr Handle);
    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    public struct LUID {
        public uint LowPart;
        public int HighPart;
    }
    [StructLayout(LayoutKind.Sequential, Pack = 4)]
    public struct TOKEN_PRIVILEGES {
        public uint PrivilegeCount;
        public LUID Luid;
        public uint Attributes;
    }
    public static void Enable(string name) {
        IntPtr token;
        if (!OpenProcessToken(GetCurrentProcess(), 0x0020 | 0x0008, out token)) {
            throw new Win32Exception(Marshal.GetLastWin32Error());
        }
        try {
            LUID luid;
            if (!LookupPrivilegeValue(null, name, out luid)) {
                throw new Win32Exception(Marshal.GetLastWin32Error());
            }
            TOKEN_PRIVILEGES privileges = new TOKEN_PRIVILEGES();
            privileges.PrivilegeCount = 1;
            privileges.Luid = luid;
            privileges.Attributes = 0x00000002;
            if (!AdjustTokenPrivileges(token, false, ref privileges, 0, IntPtr.Zero, IntPtr.Zero)) {
                throw new Win32Exception(Marshal.GetLastWin32Error());
            }
            int error = Marshal.GetLastWin32Error();
            if (error != 0) {
                throw new Win32Exception(error);
            }
        }
        finally {
            CloseHandle(token);
        }
    }
    public static void SetOwner(string path, string sid) {
        IntPtr psid;
        if (!ConvertStringSidToSid(sid, out psid)) {
            throw new Win32Exception(Marshal.GetLastWin32Error());
        }
        try {
            uint error = SetNamedSecurityInfo(path, 1, 0x00000001, psid, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero);
            if (error != 0) {
                throw new Win32Exception((int)error);
            }
        }
        finally {
            LocalFree(psid);
        }
    }
}
'@
}

function Enable-KidsGalaxyPrivilege {
    param([string]$Name)
    Initialize-KidsGalaxySecurityApi
    try {
        [KidsGalaxySecurityApi]::Enable($Name)
    }
    catch {
        $detail = $_.Exception.Message
        if ($_.Exception.InnerException) {
            $detail = $_.Exception.InnerException.Message
        }
        throw "Could not enable $Name ($detail)"
    }
}

function Set-KidsGalaxyOwner {
    param([string]$Path)
    Initialize-KidsGalaxySecurityApi
    try {
        [KidsGalaxySecurityApi]::SetOwner($Path, 'S-1-5-32-544')
    }
    catch {
        Invoke-KidsGalaxyIcacls -Argument @($Path, '/setowner', '*S-1-5-32-544') -Fail "Could not take ownership of $Path ($($_.Exception.Message))"
    }
}

function Test-KidsGalaxyDirectoryListed {
    param([string]$Path)
    $parent = [System.IO.Path]::GetDirectoryName($Path)
    $leaf = [System.IO.Path]::GetFileName($Path)
    if (-not $parent -or -not $leaf) {
        return $false
    }
    if (-not [System.IO.Directory]::Exists($parent)) {
        return $false
    }
    try {
        foreach ($directory in [System.IO.Directory]::EnumerateDirectories($parent)) {
            if ([System.IO.Path]::GetFileName($directory) -ieq $leaf) {
                return $true
            }
        }
    }
    catch {
        return $false
    }
    return $false
}

function Test-KidsGalaxyDirectoryReadable {
    param([string]$Path)
    try {
        [void][System.IO.Directory]::GetFileSystemEntries($Path)
        return $true
    }
    catch {
        return $false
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

function Grant-KidsGalaxySecretTree {
    param([string]$Path)
    $identities = Get-KidsGalaxySecretIdentities
    foreach ($identity in $identities) {
        Grant-KidsGalaxySecretAccess -Path $Path -Identity $identity -Container
    }
    Get-ChildItem -LiteralPath $Path -Force -Recurse | ForEach-Object {
        foreach ($identity in $identities) {
            Grant-KidsGalaxySecretAccess -Path $_.FullName -Identity $identity -Container:$_.PSIsContainer
        }
    }
}

function Repair-KidsGalaxySecretPath {
    param([string]$Path)
    if (-not (Test-KidsGalaxyDirectoryListed -Path $Path)) {
        return
    }
    if (Test-KidsGalaxyDirectoryReadable -Path $Path) {
        return
    }
    if (-not $PSCmdlet.ShouldProcess($Path, 'Repair secret folder access')) {
        return
    }
    Enable-KidsGalaxyPrivilege -Name 'SeTakeOwnershipPrivilege'
    Enable-KidsGalaxyPrivilege -Name 'SeRestorePrivilege'
    Enable-KidsGalaxyPrivilege -Name 'SeBackupPrivilege'
    # Take the folder first so its DACL can be rewritten, then the children.
    # Listing children before that fails when a leftover empty DACL locks them.
    Set-KidsGalaxyOwner -Path $Path
    foreach ($identity in (Get-KidsGalaxySecretIdentities)) {
        Grant-KidsGalaxySecretAccess -Path $Path -Identity $identity -Container
    }
    Get-ChildItem -LiteralPath $Path -Force -Recurse | ForEach-Object {
        Set-KidsGalaxyOwner -Path $_.FullName
    }
    Grant-KidsGalaxySecretTree -Path $Path
    Write-Output "Repaired access to $Path."
}

function Protect-KidsGalaxySecretPath {
    param([string]$Path)
    Repair-KidsGalaxySecretPath -Path $Path
    if (-not (Test-KidsGalaxyDirectoryListed -Path $Path)) {
        return
    }
    if (-not $PSCmdlet.ShouldProcess($Path, 'Restrict secret access')) {
        return
    }
    Grant-KidsGalaxySecretTree -Path $Path
    Invoke-KidsGalaxyIcacls -Argument @($Path, '/inheritance:r', '/T', '/C') -Fail "Could not remove inherited access from $Path"
    Grant-KidsGalaxySecretTree -Path $Path
}

if ($WhatIfPreference) {
    if ($RepairAccess) {
        Write-Output "Would repair secret folders in $DataRoot if they cannot be opened."
    }
    else {
        Write-Output "Would keep secrets in $DataRoot readable by SYSTEM and Administrators only."
    }
    exit 0
}

foreach ($name in @('certs', 'state', 'config', 'apps')) {
    $path = Join-Path $DataRoot $name
    if ($RepairAccess) {
        Repair-KidsGalaxySecretPath -Path $path
    }
    else {
        Protect-KidsGalaxySecretPath -Path $path
    }
}

if ($RepairAccess) {
    Write-Output 'Secret folders can be opened by the installer.'
}
else {
    Write-Output 'Room secrets stay with the service account and administrators.'
}
