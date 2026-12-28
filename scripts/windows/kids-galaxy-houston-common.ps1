# Shared helpers for the native Kids Galaxy Houston installer.
# Dot-source this file. Do not run it on its own.

function Get-KidsGalaxyProgramRoot {
    return (Join-Path ${env:ProgramFiles} 'Kids Galaxy\Houston')
}

function Get-KidsGalaxyDataRoot {
    $programData = $env:ProgramData
    if (-not $programData) {
        $programData = 'C:\ProgramData'
    }
    return (Join-Path $programData 'KidsGalaxy')
}

function Get-KidsGalaxyLanIPv4 {
    $candidates = @()
    try {
        $candidates = @(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop | Where-Object {
                $_.IPAddress -notlike '127.*' -and
                $_.IPAddress -notlike '169.254.*' -and
                $_.PrefixOrigin -ne 'WellKnown'
            })
    }
    catch {
        $candidates = @()
    }
    foreach ($item in $candidates) {
        $alias = [string]$item.InterfaceAlias
        if ($alias -match 'Loopback|vEthernet|WSL|Hyper-V|Bluetooth|Default Switch') {
            continue
        }
        if ($item.IPAddress) {
            return [string]$item.IPAddress
        }
    }
    return '127.0.0.1'
}

function Test-KidsGalaxyAdministrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

function Get-KidsGalaxyBrowser {
    $places = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) | Where-Object { $_ }
    foreach ($program in @('Google\Chrome\Application\chrome.exe', 'Microsoft\Edge\Application\msedge.exe')) {
        foreach ($place in $places) {
            $candidate = Join-Path $place $program
            if (Test-Path -LiteralPath $candidate) {
                return $candidate
            }
        }
    }
    return $null
}
