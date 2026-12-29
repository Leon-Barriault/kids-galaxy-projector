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

function Get-KidsGalaxyHiddenLauncher {
    $launcher = Join-Path (Get-KidsGalaxyProgramRoot) 'host\KidsGalaxyHidden.exe'
    if (Test-Path -LiteralPath $launcher) {
        return $launcher
    }
    return $null
}

function Start-KidsGalaxyHiddenScript {
    param(
        [string]$ScriptPath,
        [string[]]$ArgumentList = @(),
        [switch]$Sta,
        [switch]$Wait,
        [switch]$NonInteractive
    )
    $launcher = Get-KidsGalaxyHiddenLauncher
    $arguments = @()
    if ($Wait) {
        $arguments += '-Wait'
    }
    if ($Sta) {
        $arguments += '-STA'
    }
    if ($NonInteractive) {
        $arguments += '-NonInteractive'
    }
    $arguments += @('-File', $ScriptPath)
    if ($ArgumentList) {
        $arguments += $ArgumentList
    }
    if ($launcher) {
        if ($Wait) {
            $process = Start-Process -FilePath $launcher -ArgumentList $arguments -Wait -PassThru
            return $process.ExitCode
        }
        Start-Process -FilePath $launcher -ArgumentList $arguments | Out-Null
        return 0
    }
    $powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $fallback = @('-NoProfile', '-ExecutionPolicy', 'Bypass')
    if ($Sta) {
        $fallback += '-STA'
    }
    if ($NonInteractive) {
        $fallback += '-NonInteractive'
    }
    $fallback += @('-File', $ScriptPath)
    if ($ArgumentList) {
        $fallback += $ArgumentList
    }
    if ($Wait) {
        $process = Start-Process -FilePath $powershell -ArgumentList $fallback -Wait -PassThru -WindowStyle Hidden
        return $process.ExitCode
    }
    Start-Process -FilePath $powershell -ArgumentList $fallback -WindowStyle Hidden | Out-Null
    return 0
}

function Initialize-KidsGalaxyHealthProbe {
    if ('KidsGalaxyHealthProbe' -as [type]) {
        return
    }
    Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Net;
using System.Text.RegularExpressions;
public static class KidsGalaxyHealthProbe {
    public static bool IsOk() {
        string body;
        if (!TryRead(3000, out body)) {
            return false;
        }
        return Regex.IsMatch(body, "\"status\"\\s*:\\s*\"ok\"");
    }
    public static bool IsOpen() {
        string body;
        return TryRead(2000, out body);
    }
    private static bool TryRead(int timeoutMs, out string body) {
        body = "";
        try {
            HttpWebRequest request = (HttpWebRequest)WebRequest.Create("http://127.0.0.1:8000/health");
            request.Timeout = timeoutMs;
            request.ReadWriteTimeout = timeoutMs;
            request.Method = "GET";
            using (HttpWebResponse response = (HttpWebResponse)request.GetResponse())
            using (StreamReader reader = new StreamReader(response.GetResponseStream())) {
                body = reader.ReadToEnd();
                return true;
            }
        }
        catch {
            return false;
        }
    }
}
'@
}

function Test-KidsGalaxyHealth {
    Initialize-KidsGalaxyHealthProbe
    return [KidsGalaxyHealthProbe]::IsOk()
}

function Wait-KidsGalaxyHealth {
    param([int]$Seconds = 40)
    $deadline = (Get-Date).AddSeconds($Seconds)
    $announced = $false
    while ((Get-Date) -lt $deadline) {
        if (Test-KidsGalaxyHealth) {
            return $true
        }
        if (-not $announced) {
            # Write-Host, not Write-Output: callers test this function with
            # if (-not (Wait-KidsGalaxyHealth)), and extra pipeline output
            # would make a failed wait look like success.
            Write-Host (Get-KidsGalaxyText -English 'Waiting for Houston...' -French 'En attente de Houston...')
            $announced = $true
        }
        Start-Sleep -Seconds 2
    }
    return $false
}

function Wait-KidsGalaxyStopped {
    param([int]$Seconds = 20)
    Initialize-KidsGalaxyHealthProbe
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (-not [KidsGalaxyHealthProbe]::IsOpen()) {
            return $true
        }
        Start-Sleep -Seconds 1
    }
    return $false
}

# Windows forgets a service only when nothing uses it any more, and a new one with the
# same name cannot be installed before that. A service that keeps failing is also started
# again by Windows, so it is stopped here as often as needed.
function Wait-KidsGalaxyServiceGone {
    param(
        [string]$Name,
        [int]$Seconds = 30
    )
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        $service = Get-Service -Name $Name -ErrorAction SilentlyContinue
        if (-not $service) {
            return $true
        }
        if ($service.Status -ne 'Stopped') {
            try {
                Stop-Service -Name $Name -Force -ErrorAction Stop
            }
            catch {
                # Mostly the service went away while it was stopping. The next look tells.
                Write-Verbose $_.Exception.Message
            }
        }
        $service.Dispose()
        Start-Sleep -Seconds 1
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
