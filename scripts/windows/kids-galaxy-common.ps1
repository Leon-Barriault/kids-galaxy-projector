# Shared helpers for the Kids Galaxy Windows scripts.
# Dot-source this file. Do not run it on its own.

function Get-KidsGalaxyDefaultDistro {
    param([string]$Requested)

    if ($Requested) {
        return $Requested
    }

    $base = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Lxss'
    $defaultId = (Get-ItemProperty -Path $base -ErrorAction SilentlyContinue).DefaultDistribution
    if ($defaultId) {
        $key = Join-Path $base $defaultId
        $name = (Get-ItemProperty -Path $key -ErrorAction SilentlyContinue).DistributionName
        if ($name) {
            return [string]$name
        }
    }

    $raw = & wsl.exe -l -q 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $raw) {
        throw 'No Linux distro was found. In PowerShell run: wsl -l -q'
    }
    $text = (($raw | Out-String) -replace "`0", '')
    foreach ($line in ($text -split "`r?`n")) {
        $clean = $line.Trim()
        $clean = $clean -replace '^\xEF\xBB\xBF', ''
        $clean = $clean -replace '\s*\(Default\)\s*$', ''
        if (-not $clean) {
            continue
        }
        if ($clean -match '^(docker-desktop|docker-desktop-data)$') {
            continue
        }
        return $clean
    }
    throw 'No Linux distro was found. In PowerShell run: wsl -l -q'
}

function Get-KidsGalaxyDefaultUser {
    param(
        [string]$Requested,
        [string]$DistroName
    )

    if ($Requested) {
        return $Requested
    }
    $raw = & wsl.exe -d $DistroName -- whoami
    if ($LASTEXITCODE -ne 0) {
        throw "Could not ask $DistroName for its Linux user."
    }
    $name = ((($raw | Out-String) -replace "`0", '').Trim() -split '\s+')[0]
    if (-not $name) {
        throw "Could not ask $DistroName for its Linux user."
    }
    return $name
}

# Chrome installs for one person when that person is not an administrator, so
# look there too. Edge is on every Windows PC and draws the same galaxy.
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

function Save-KidsGalaxyShortcut {
    param(
        [string]$Name,
        [string]$Browser,
        [string[]]$Argument
    )

    $desktop = [Environment]::GetFolderPath('Desktop')
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut((Join-Path $desktop "$Name.lnk"))
    $shortcut.TargetPath = $Browser
    $shortcut.Arguments = $Argument -join ' '
    $shortcut.WorkingDirectory = $env:USERPROFILE
    $shortcut.Description = $Name
    $shortcut.Save()
}

# The manager page gets a window without tabs on this PC's own screen. 0,0 is the
# corner of the main display, and the wall is on the other one. It has a browser
# profile of its own, away from the wall and from anyone's saved passwords.
function Get-KidsGalaxyManagerArgument {
    $managerProfile = Join-Path $env:LOCALAPPDATA 'KidsGalaxyManager'
    return @(
        '--no-first-run',
        '--no-default-browser-check',
        '--window-position=0,0',
        '--start-maximized',
        "--user-data-dir=`"$managerProfile`"",
        '--app=http://127.0.0.1:8000/manager'
    )
}
