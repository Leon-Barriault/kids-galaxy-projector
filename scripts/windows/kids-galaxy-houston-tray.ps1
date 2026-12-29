# Tray controls for a native Houston room. Closing the tray does not stop Houston.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param()

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

if ($WhatIfPreference) {
    Write-Output 'Would show the Kids Galaxy tray icon.'
    Write-Output 'Would offer the wizard, pairing, the wall, the manager page, start, and stop.'
    exit 0
}

if ([System.Threading.Thread]::CurrentThread.ApartmentState -ne 'STA') {
    Start-KidsGalaxyHiddenScript -ScriptPath $PSCommandPath -Sta | Out-Null
    exit 0
}

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$french = (Get-KidsGalaxyUiLanguage) -eq 'fr'
$labels = @{
    Title   = 'Kids Galaxy Houston'
    Setup   = $(if ($french) { 'Ouvrir l''assistant' } else { 'Open the setup wizard' })
    Link    = $(if ($french) { 'Jumeler une tablette' } else { 'Link a tablet' })
    Wall    = $(if ($french) { 'Ouvrir le mur du projecteur' } else { 'Open the projector wall' })
    Manager = $(if ($french) { 'Ouvrir la page de gestion' } else { 'Open the manager page' })
    Start   = $(if ($french) { 'Démarrer Houston' } else { 'Start Houston' })
    Stop    = $(if ($french) { 'Arrêter Houston' } else { 'Stop Houston' })
    Status  = $(if ($french) { 'État du service' } else { 'Service status' })
    Exit    = $(if ($french) { 'Fermer la barre' } else { 'Close the tray' })
}

function Invoke-KidsGalaxyTrayScript {
    param(
        [string]$Name,
        [switch]$Visible
    )
    $script = Join-Path $PSScriptRoot $Name
    if ($Visible) {
        $powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        Start-Process -FilePath $powershell -ArgumentList @(
            '-NoProfile',
            '-ExecutionPolicy',
            'Bypass',
            '-File',
            $script
        ) | Out-Null
        return
    }
    Start-KidsGalaxyHiddenScript -ScriptPath $script | Out-Null
}

$menu = New-Object System.Windows.Forms.ContextMenuStrip
[void]$menu.Items.Add($labels.Setup, $null, { Invoke-KidsGalaxyTrayScript 'kids-galaxy-houston-open-setup.ps1' })
[void]$menu.Items.Add($labels.Link, $null, {
    $script = Join-Path $PSScriptRoot 'kids-galaxy-houston-enroll.ps1'
    $powershell = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    Start-Process -FilePath $powershell -ArgumentList @(
        '-NoProfile',
        '-ExecutionPolicy',
        'Bypass',
        '-File',
        $script
    ) | Out-Null
})
[void]$menu.Items.Add($labels.Wall, $null, { Invoke-KidsGalaxyTrayScript 'kids-galaxy-houston-open-wall.ps1' })
[void]$menu.Items.Add($labels.Manager, $null, { Invoke-KidsGalaxyTrayScript 'kids-galaxy-houston-open-manager.ps1' })
[void]$menu.Items.Add($labels.Start, $null, { Invoke-KidsGalaxyTrayScript 'kids-galaxy-houston-start.ps1' })
[void]$menu.Items.Add($labels.Stop, $null, { Invoke-KidsGalaxyTrayScript 'kids-galaxy-houston-stop.ps1' })
[void]$menu.Items.Add($labels.Status, $null, { Invoke-KidsGalaxyTrayScript 'kids-galaxy-houston-status.ps1' -Visible })
[void]$menu.Items.Add($labels.Exit, $null, { $tray.Visible = $false; [System.Windows.Forms.Application]::Exit() })

$tray = New-Object System.Windows.Forms.NotifyIcon
$tray.Icon = [System.Drawing.SystemIcons]::Application
$tray.Text = $labels.Title
$tray.ContextMenuStrip = $menu
$tray.Visible = $true
$tray.Add_DoubleClick({ Invoke-KidsGalaxyTrayScript 'kids-galaxy-houston-open-setup.ps1' })

[System.Windows.Forms.Application]::Run()
$tray.Dispose()
