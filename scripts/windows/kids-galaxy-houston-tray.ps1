# Tray controls for a native Houston room. Closing the tray does not stop Houston.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if ($WhatIfPreference) {
    Write-Output 'Would show the Kids Galaxy tray icon.'
    Write-Output 'Would offer the wizard, pairing, the wall, the manager page, start, and stop.'
    Write-Output 'Would tell when Houston is ready and when it stops.'
    exit 0
}

if ([System.Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
    Start-KidsGalaxyHiddenScript -ScriptPath $PSCommandPath -Sta | Out-Null
    exit 0
}

# One icon is enough: setup and the sign-in to Windows both start this script.
$isFirst = $false
$onlyOne = New-Object System.Threading.Mutex($true, $KidsGalaxyTrayName, [ref]$isFirst)
if (-not $isFirst) {
    $onlyOne.Dispose()
    exit 0
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

function Start-KidsGalaxyTrayScript {
    param(
        [string]$Name,
        [string[]]$ArgumentList = @()
    )
    Start-KidsGalaxyHiddenScript -ScriptPath (Join-Path $PSScriptRoot $Name) -ArgumentList $ArgumentList | Out-Null
}

$menu = New-Object System.Windows.Forms.ContextMenuStrip
$entries = [ordered]@{
    Setup   = @{ English = 'Open the setup wizard'; French = 'Ouvrir l''assistant'; Run = { Start-KidsGalaxyTrayScript 'kids-galaxy-houston-open-setup.ps1' } }
    Link    = @{ English = 'Link a tablet'; French = 'Jumeler une tablette'; Run = { Start-KidsGalaxyTrayScript 'kids-galaxy-houston-enroll.ps1' } }
    Wall    = @{ English = 'Open the projector wall'; French = 'Ouvrir le mur du projecteur'; Run = { Start-KidsGalaxyTrayScript 'kids-galaxy-houston-open-wall.ps1' } }
    Manager = @{ English = 'Open the manager page'; French = 'Ouvrir la page de gestion'; Run = { Start-KidsGalaxyTrayScript 'kids-galaxy-houston-open-manager.ps1' } }
    Start   = @{ English = 'Start Houston'; French = 'Démarrer Houston'; Run = { Start-KidsGalaxyTrayScript 'kids-galaxy-houston-start.ps1' @('-Show') } }
    Stop    = @{ English = 'Stop Houston'; French = 'Arrêter Houston'; Run = { Start-KidsGalaxyTrayScript 'kids-galaxy-houston-stop.ps1' @('-Show') } }
    Status  = @{ English = 'Service status and logs'; French = 'État du service et journaux'; Run = { Start-KidsGalaxyTrayScript 'kids-galaxy-houston-status.ps1' @('-Show') } }
    Exit    = @{ English = 'Close the tray'; French = 'Fermer la barre'; Run = { [System.Windows.Forms.Application]::Exit() } }
}
foreach ($key in $entries.Keys) {
    if ($key -in @('Start', 'Exit')) {
        [void]$menu.Items.Add((New-Object System.Windows.Forms.ToolStripSeparator))
    }
    $entries[$key].Line = $menu.Items.Add('', $null, $entries[$key].Run)
}

$iconFile = Join-Path (Get-KidsGalaxyProgramRoot) 'host\kids-galaxy.ico'
$running = [System.Drawing.SystemIcons]::Application
if (Test-Path -LiteralPath $iconFile) {
    $running = New-Object System.Drawing.Icon($iconFile, [System.Windows.Forms.SystemInformation]::SmallIconSize)
}

# The same planet without its colours, for a room that does not run.
function Get-KidsGalaxyGreyIcon {
    param([System.Drawing.Icon]$Icon)
    $picture = $Icon.ToBitmap()
    $grey = New-Object System.Drawing.Bitmap($picture.Width, $picture.Height)
    $canvas = [System.Drawing.Graphics]::FromImage($grey)
    [System.Windows.Forms.ControlPaint]::DrawImageDisabled($canvas, $picture, 0, 0, [System.Drawing.Color]::Transparent)
    $canvas.Dispose()
    return [System.Drawing.Icon]::FromHandle($grey.GetHicon())
}
$resting = Get-KidsGalaxyGreyIcon -Icon $running

$tray = New-Object System.Windows.Forms.NotifyIcon
$tray.ContextMenuStrip = $menu
$tray.Add_DoubleClick({ Start-KidsGalaxyTrayScript 'kids-galaxy-houston-open-setup.ps1' })

$states = @{
    running  = @{ English = 'Houston is ready.'; French = 'Houston est prêt.' }
    starting = @{ English = 'Houston is starting.'; French = 'Houston démarre.' }
    stopped  = @{ English = 'Houston is stopped.'; French = 'Houston est arrêté.' }
    missing  = @{ English = 'Houston is not installed.'; French = 'Houston n''est pas installé.' }
}
$script:shown = ''
$script:waits = 0

function Update-KidsGalaxyTray {
    $state = Get-KidsGalaxyRoomState
    $sentence = Get-KidsGalaxyText -English $states[$state].English -French $states[$state].French
    $tray.Icon = if ($state -eq 'running') { $running } else { $resting }
    $tray.Text = "Kids Galaxy - $sentence"
    foreach ($entry in $entries.Values) {
        $entry.Line.Text = Get-KidsGalaxyText -English $entry.English -French $entry.French
    }
    $isUp = $state -eq 'running'
    foreach ($key in @('Setup', 'Link', 'Wall', 'Manager')) {
        $entries[$key].Line.Enabled = $isUp
    }
    $entries['Start'].Line.Enabled = $state -eq 'stopped'
    $entries['Stop'].Line.Enabled = $state -in @('running', 'starting')
    # Houston needs a moment after Windows. Only the end of a wait is news.
    if ($state -eq 'starting') {
        $script:waits++
        if ($script:waits -ne 20) {
            return
        }
        $sentence = Get-KidsGalaxyText `
            -English 'Houston does not answer yet. Choose Service status and logs.' `
            -French 'Houston ne répond pas encore. Choisissez État du service et journaux.'
    }
    elseif ($state -eq $script:shown) {
        return
    }
    else {
        $script:waits = 0
    }
    $script:shown = $state
    $tray.ShowBalloonTip(5000, 'Kids Galaxy', $sentence, [System.Windows.Forms.ToolTipIcon]::None)
}

$timer = New-Object System.Windows.Forms.Timer
$timer.Interval = 4000
$timer.Add_Tick({ Update-KidsGalaxyTray })
$tray.Visible = $true
Update-KidsGalaxyTray
$timer.Start()

[System.Windows.Forms.Application]::Run()
$timer.Stop()
$tray.Visible = $false
$tray.Dispose()
$onlyOne.ReleaseMutex()
$onlyOne.Dispose()
