# Tell whether the room runs, where tablets find it, and where the logs are.
#Requires -Version 5.1

param(
    # From the Start menu or the tray: in a box that stays, with a way to the logs.
    [switch]$Show
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

$logDir = Join-Path (Get-KidsGalaxyDataRoot) 'logs'
$words = @{
    running  = (Get-KidsGalaxyText -English 'running' -French 'en marche')
    starting = (Get-KidsGalaxyText -English 'starting' -French 'démarre')
    stopped  = (Get-KidsGalaxyText -English 'stopped' -French 'arrêté')
    missing  = (Get-KidsGalaxyText -English 'not installed' -French 'non installé')
}

$door = 'missing'
$gateway = Get-Service -Name 'KidsGalaxyGateway' -ErrorAction SilentlyContinue
if ($gateway) {
    $door = if ($gateway.Status -eq 'Running') { 'running' } else { 'stopped' }
}

$nbsp = [char]0x00A0
$colon = Get-KidsGalaxyText -English ':' -French "${nbsp}:"
$state = Get-KidsGalaxyRoomState
$lines = @(
    ('Houston' + $colon + ' ' + $words[$state])
    ((Get-KidsGalaxyText -English 'Tablet door' -French 'Porte des tablettes') + $colon + ' ' + $words[$door])
)
if ($state -eq 'running') {
    # The same words as on the setup page. Invoke-RestMethod of Windows PowerShell breaks accents.
    $page = New-Object System.Net.WebClient
    $page.Encoding = [System.Text.Encoding]::UTF8
    try {
        $room = $page.DownloadString('http://127.0.0.1:8000/api/setup/wizard') | ConvertFrom-Json
        $lines += (Get-KidsGalaxyText -English 'Name of the room' -French 'Nom de la salle') + $colon + ' ' + $room.system_name
        $lines += (Get-KidsGalaxyText -English 'Address for tablets' -French 'Adresse pour les tablettes') + $colon + ' ' + $room.tablet_url
    }
    catch {
        Write-Verbose $_.Exception.Message
    }
    finally {
        $page.Dispose()
    }
}
$lines += (Get-KidsGalaxyText -English 'Logs' -French 'Journaux') + $colon + " $logDir"

Write-Output 'Kids Galaxy Houston'
$lines | ForEach-Object { Write-Output $_ }
if (Test-Path -LiteralPath $logDir) {
    Get-ChildItem -LiteralPath $logDir -File | Sort-Object LastWriteTime -Descending | Select-Object -First 8 | ForEach-Object {
        Write-Output ('  {0}' -f $_.Name)
    }
}

if ($Show) {
    $question = Get-KidsGalaxyText -English 'Open the folder with the logs?' -French "Ouvrir le dossier des journaux${nbsp}?"
    $answer = Show-KidsGalaxyBox -Text (($lines -join "`n") + "`n`n" + $question) -Buttons 'YesNo'
    if ($answer -eq 'Yes') {
        Start-Process -FilePath (Join-Path $env:SystemRoot 'explorer.exe') -ArgumentList "`"$logDir`""
    }
}
