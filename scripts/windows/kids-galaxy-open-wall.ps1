# Open the wall page in Chrome on Windows.
# Safe to run again. It also leaves a kiosk shortcut on the desktop.
#Requires -Version 5.1

$ErrorActionPreference = 'Stop'
$Url = 'http://127.0.0.1:8000/'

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

$browser = Get-KidsGalaxyBrowser
if (-not $browser) {
    Write-Output 'Chrome is not installed on Windows.'
    Write-Output "Open a browser and go to $Url"
    exit 1
}
$name = 'Chrome'
$kiosk = @('--kiosk')
if ($browser -like '*msedge.exe') {
    $name = 'Microsoft Edge'
    $kiosk += '--edge-kiosk-type=fullscreen'
}

$wallProfile = Join-Path $env:LOCALAPPDATA 'KidsGalaxyWall'
New-Item -ItemType Directory -Force -Path $wallProfile | Out-Null

# Nothing may cover the sky: no welcome page, no "make this your browser", and no
# "restore pages?" after somebody pulled the plug.
$switches = @(
    '--no-first-run',
    '--no-default-browser-check',
    '--hide-crash-restore-bubble',
    '--autoplay-policy=no-user-gesture-required',
    "--user-data-dir=`"$wallProfile`"",
    $Url
)

$desktop = [Environment]::GetFolderPath('Desktop')
$shortcutPath = Join-Path $desktop 'Kids Galaxy wall.lnk'
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $browser
$shortcut.Arguments = ($kiosk + $switches) -join ' '
$shortcut.WorkingDirectory = $env:USERPROFILE
$shortcut.Description = 'Kids Galaxy wall'
$shortcut.Save()

Start-Process -FilePath $browser -ArgumentList (@('--new-window', '--start-fullscreen') + $switches)
Write-Output "$name is opening the wall page."
Write-Output 'A kiosk shortcut named Kids Galaxy wall is on the desktop.'
