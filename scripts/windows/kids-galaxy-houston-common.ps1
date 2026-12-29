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

function Test-KidsGalaxyFrenchUi {
    $culture = [System.Globalization.CultureInfo]::CurrentUICulture
    return $culture.Name -like 'fr*'
}

function Get-KidsGalaxyUiLanguage {
    $saved = Join-Path (Get-KidsGalaxyDataRoot) 'config\ui-language.txt'
    if (Test-Path -LiteralPath $saved) {
        $value = ((Get-Content -LiteralPath $saved -Raw) + '').Trim().ToLowerInvariant()
        if ($value -like 'fr*') {
            return 'fr'
        }
        if ($value -like 'en*') {
            return 'en'
        }
    }
    if (Test-KidsGalaxyFrenchUi) {
        return 'fr'
    }
    return 'en'
}

function Get-KidsGalaxyText {
    param(
        [string]$English,
        [string]$French
    )
    if ((Get-KidsGalaxyUiLanguage) -eq 'fr') {
        return $French
    }
    return $English
}

function Show-KidsGalaxyMessage {
    param(
        [string]$English,
        [string]$French
    )
    $text = Get-KidsGalaxyText -English $English -French $French
    Add-Type -AssemblyName System.Windows.Forms | Out-Null
    [void][System.Windows.Forms.MessageBox]::Show($text, 'Kids Galaxy Houston')
}

function Open-KidsGalaxyDefaultBrowser {
    param([string]$Url)
    Start-Process -FilePath $Url
}

function Request-KidsGalaxyAdministrator {
    param([string]$ScriptPath)
    if (Test-KidsGalaxyAdministrator) {
        return $true
    }
    $powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$ScriptPath`""
    Start-Process -FilePath $powershell -Verb RunAs -ArgumentList $arguments | Out-Null
    return $false
}

function Test-KidsGalaxyWebView2 {
    $ids = @(
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}',
        'HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}',
        'HKCU:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}'
    )
    foreach ($id in $ids) {
        if (Test-Path -LiteralPath $id) {
            return $true
        }
    }
    return $false
}

function Test-KidsGalaxyHealth {
    try {
        $answer = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 3
        return ($answer.Content -match '"status"\s*:\s*"ok"')
    }
    catch {
        return $false
    }
}

function Wait-KidsGalaxyHealth {
    param([int]$Seconds = 40)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-KidsGalaxyHealth) {
            return $true
        }
        Start-Sleep -Seconds 2
    }
    return $false
}

function Wait-KidsGalaxyStopped {
    param([int]$Seconds = 20)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest -Uri 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 2 | Out-Null
            Start-Sleep -Seconds 1
        }
        catch {
            return $true
        }
    }
    return $false
}

function Wait-KidsGalaxyProgramIdle {
    param(
        [string]$ProgramRoot = '',
        [int]$Seconds = 20
    )
    if (-not $ProgramRoot) {
        $ProgramRoot = Get-KidsGalaxyProgramRoot
    }
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        $busy = $false
        foreach ($name in @('KidsGalaxyGateway', 'KidsGalaxyHouston')) {
            $service = Get-Service -Name $name -ErrorAction SilentlyContinue
            if ($service -and $service.Status -ne 'Stopped') {
                $busy = $true
            }
        }
        $holders = @(Get-Process -Name @('python', 'nginx', 'KidsGalaxyHouston', 'KidsGalaxyGateway') -ErrorAction SilentlyContinue | Where-Object {
                $_.Path -and $_.Path.StartsWith($ProgramRoot, [System.StringComparison]::OrdinalIgnoreCase)
            })
        if ($holders.Count -gt 0) {
            $busy = $true
        }
        if (-not $busy) {
            return $true
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

function Stop-KidsGalaxyProgramProcesses {
    param([string]$ProgramRoot = '')
    if (-not $ProgramRoot) {
        $ProgramRoot = Get-KidsGalaxyProgramRoot
    }
    Get-Process -Name @('python', 'nginx', 'KidsGalaxyHouston', 'KidsGalaxyGateway') -ErrorAction SilentlyContinue |
        Where-Object { $_.Path -and $_.Path.StartsWith($ProgramRoot, [System.StringComparison]::OrdinalIgnoreCase) } |
        ForEach-Object { Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue }
}
