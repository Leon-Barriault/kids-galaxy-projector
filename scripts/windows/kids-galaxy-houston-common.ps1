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
    $value = ''
    try {
        $value = [System.IO.File]::ReadAllText($saved).Trim().ToLowerInvariant()
    }
    catch {
        # The everyday account of the room may not open that folder. Its Windows has a language too.
        Write-Verbose $_.Exception.Message
    }
    if ($value -like 'fr*') {
        return 'fr'
    }
    if ($value -like 'en*') {
        return 'en'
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

# In front of every other window: it often tells something that is typed elsewhere.
function Show-KidsGalaxyBox {
    param(
        [string]$Text,
        [string]$Buttons = 'OK'
    )
    Add-Type -AssemblyName System.Windows.Forms | Out-Null
    $front = New-Object System.Windows.Forms.Form
    $front.TopMost = $true
    try {
        return [string][System.Windows.Forms.MessageBox]::Show($front, $Text, 'Kids Galaxy Houston', $Buttons)
    }
    finally {
        $front.Dispose()
    }
}

function Show-KidsGalaxyMessage {
    param(
        [string]$English,
        [string]$French
    )
    [void](Show-KidsGalaxyBox -Text (Get-KidsGalaxyText -English $English -French $French))
}

function Open-KidsGalaxyDefaultBrowser {
    param([string]$Url)
    Start-KidsGalaxyAsPerson -Target $Url
}

# With -Show the script that is started again tells its result in a box, because it has
# no window of its own.
function Request-KidsGalaxyAdministrator {
    param(
        [string]$ScriptPath,
        [switch]$Show
    )
    if (Test-KidsGalaxyAdministrator) {
        return $true
    }
    $powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$ScriptPath`""
    if (-not $Show) {
        Start-Process -FilePath $powershell -Verb RunAs -ArgumentList $arguments | Out-Null
        return $false
    }
    try {
        Start-Process -FilePath $powershell -Verb RunAs -WindowStyle Hidden -ArgumentList "$arguments -Show" | Out-Null
    }
    catch {
        # Somebody chose No when Windows asked.
        Show-KidsGalaxyMessage `
            -English 'This needs an administrator of this computer. Nothing was changed.' `
            -French 'Il faut un administrateur de cet ordinateur. Rien n''a été changé.'
    }
    return $false
}

# A program started from an administrator window would run as administrator too.
# The desktop starts it as the person who sits here.
function Start-KidsGalaxyAsPerson {
    param([string]$Target)
    if (Test-KidsGalaxyAdministrator) {
        Start-Process -FilePath (Join-Path $env:SystemRoot 'explorer.exe') -ArgumentList "`"$Target`"" | Out-Null
        return
    }
    Start-Process -FilePath $Target | Out-Null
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

# For the entries that open a page of the room. Says why when there is none.
function Wait-KidsGalaxyReady {
    if ((Get-KidsGalaxyRoomState) -eq 'stopped') {
        Show-KidsGalaxyMessage `
            -English 'Houston is stopped. Choose Start Houston in the Start menu first.' `
            -French 'Houston est arrêté. Choisissez d''abord Démarrer Houston dans le menu Démarrer.'
        return $false
    }
    if (Wait-KidsGalaxyHealth -Seconds 30) {
        return $true
    }
    $log = Join-Path (Get-KidsGalaxyDataRoot) 'logs\install.log'
    Show-KidsGalaxyMessage `
        -English "Houston is not ready on this computer. See $log, then run KidsGalaxyServer-Setup.exe again." `
        -French "Houston n'est pas prêt sur cet ordinateur. Consultez $log, puis relancez KidsGalaxyServer-Setup.exe."
    return $false
}

# The two ports of the room. A room in Ubuntu or Docker on the same computer uses them too.
$KidsGalaxyPorts = @(8000, 8443)

function Get-KidsGalaxyListener {
    param([int]$Port)
    return @(Get-NetTCPConnection -State Listen -LocalPort $Port -ErrorAction SilentlyContinue)
}

function Get-KidsGalaxyPortHolder {
    foreach ($port in $KidsGalaxyPorts) {
        foreach ($listener in (Get-KidsGalaxyListener -Port $port)) {
            $holder = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
            $name = if ($holder) { $holder.ProcessName } else { 'Windows' }
            return [pscustomobject]@{ Port = $port; Program = $name }
        }
    }
    return $null
}

# Another server can answer the health check while ours waits for its port.
function Test-KidsGalaxyOwnServer {
    param([string]$ProgramRoot = (Get-KidsGalaxyProgramRoot))
    foreach ($listener in (Get-KidsGalaxyListener -Port 8000)) {
        $holder = Get-Process -Id $listener.OwningProcess -ErrorAction SilentlyContinue
        if ($holder -and $holder.Path -and $holder.Path.StartsWith($ProgramRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
            return $true
        }
    }
    return $false
}

function Get-KidsGalaxyPortText {
    param($Holder)
    $english = 'Port {0} of this computer is already used by {1}. If this computer ran the room with Ubuntu or Docker, stop that room first. Then run setup again.'
    $french = 'Le port {0} de cet ordinateur est déjà utilisé par {1}. Si cet ordinateur faisait marcher la salle avec Ubuntu ou Docker, arrêtez d''abord cette salle. Relancez ensuite l''installation.'
    return ((Get-KidsGalaxyText -English $english -French $french) -f $Holder.Port, $Holder.Program)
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

# A service that is just starting refuses to stop, so one attempt is not enough.
function Stop-KidsGalaxyService {
    param(
        [string]$Name,
        [int]$Seconds = 30
    )
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        $service = Get-Service -Name $Name -ErrorAction SilentlyContinue
        if (-not $service -or $service.Status -eq 'Stopped') {
            return $true
        }
        try {
            Stop-Service -Name $Name -Force -ErrorAction Stop
        }
        catch {
            Write-Verbose $_.Exception.Message
            Start-Sleep -Seconds 1
        }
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

$KidsGalaxyTrayName = 'Local\KidsGalaxyHoustonTray'

function Test-KidsGalaxyTray {
    $found = $null
    try {
        if (-not [System.Threading.Mutex]::TryOpenExisting($KidsGalaxyTrayName, [ref]$found)) {
            return $false
        }
    }
    catch [System.UnauthorizedAccessException] {
        # It belongs to the person who sits here, and this script runs for an administrator.
        return $true
    }
    $found.Dispose()
    return $true
}

# The tray and the setup window keep files of the program open.
function Close-KidsGalaxyWindows {
    Get-Process -Name 'KidsGalaxySetupHost' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Get-CimInstance Win32_Process -Filter "Name = 'powershell.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -and $_.CommandLine -like '*kids-galaxy-houston-tray.ps1*' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
}

# 'running', 'starting', 'stopped' or 'missing'. Asks the service first: on Windows a
# question to a closed port takes two seconds, and the tray asks often.
function Get-KidsGalaxyRoomState {
    $service = Get-Service -Name 'KidsGalaxyHouston' -ErrorAction SilentlyContinue
    if (-not $service) {
        return 'missing'
    }
    if ($service.Status -eq 'Stopped') {
        return 'stopped'
    }
    if ($service.Status -eq 'Running' -and (Test-KidsGalaxyHealth)) {
        return 'running'
    }
    return 'starting'
}
