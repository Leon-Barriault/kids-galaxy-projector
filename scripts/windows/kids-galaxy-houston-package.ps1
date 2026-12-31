# Build KidsGalaxyServer-Setup.exe from pinned Windows runtimes.
# Downloads are checked with SHA-256. -WhatIf prints the plan and writes nothing.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [string]$RepoRoot = '',
    [string]$OutputDir = ''
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

if (-not $RepoRoot) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
}

$packaging = Join-Path $RepoRoot 'packaging\windows'
$pinsPath = Join-Path $packaging 'pins.json'
$downloadDir = Join-Path $packaging 'downloads'
$stageDir = Join-Path $packaging 'stage'
# GitHub puts the two signed tablet apps here before it builds the installer.
$appFiles = @('kids-galaxy.apk', 'kids-galaxy-manager.apk') | ForEach-Object { Join-Path $packaging "apps\$_" }
if (-not $OutputDir) {
    $OutputDir = Join-Path $packaging 'output'
}

function Get-KidsGalaxyPins {
    $raw = Get-Content -LiteralPath $pinsPath -Raw
    return ($raw | ConvertFrom-Json)
}

function Assert-KidsGalaxyHash {
    param(
        [string]$Path,
        [string]$Expected
    )
    $actual = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
    $wanted = $Expected.ToLowerInvariant()
    if ($actual -ne $wanted) {
        throw "SHA-256 mismatch for $Path. Expected $wanted, got $actual."
    }
}

function Save-KidsGalaxyPinnedFile {
    param(
        [string]$Url,
        [string]$Destination,
        [string]$Sha256
    )
    if ((Test-Path -LiteralPath $Destination)) {
        try {
            Assert-KidsGalaxyHash -Path $Destination -Expected $Sha256
            Write-Output "Already have $(Split-Path -Leaf $Destination)."
            return
        }
        catch {
            Remove-Item -LiteralPath $Destination -Force
        }
    }
    Write-Output "Downloading $Url"
    Invoke-WebRequest -Uri $Url -OutFile $Destination -UseBasicParsing
    Assert-KidsGalaxyHash -Path $Destination -Expected $Sha256
}

function Copy-KidsGalaxyHoustonSource {
    param(
        [string]$Source,
        [string]$Destination
    )
    if (Test-Path -LiteralPath $Destination) {
        Remove-Item -LiteralPath $Destination -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $Destination | Out-Null
    $exclude = @('tests', 'uploads', 'state', 'certs', 'apps', '__pycache__', '.pytest_cache', '.ruff_cache')
    Get-ChildItem -LiteralPath $Source -Force | ForEach-Object {
        if ($exclude -contains $_.Name) {
            return
        }
        $target = Join-Path $Destination $_.Name
        Copy-Item -LiteralPath $_.FullName -Destination $target -Recurse -Force
    }
}

$pins = Get-KidsGalaxyPins

if ($WhatIfPreference) {
    Write-Output 'Kids Galaxy Houston package dry run. Nothing will be downloaded or written.'
    Write-Output ("Python {0} {1}" -f $pins.python.version, $pins.python.sha256)
    Write-Output ("WinSW {0} {1}" -f $pins.winsw.version, $pins.winsw.sha256)
    Write-Output ("nginx {0} {1}" -f $pins.nginx.version, $pins.nginx.sha256)
    Write-Output ("OpenSSL {0} {1}" -f $pins.openssl.version, $pins.openssl.sha256)
    Write-Output ("Inno Setup {0} {1}" -f $pins.innoSetup.version, $pins.innoSetup.sha256)
    Write-Output ("WebView2 {0}" -f $pins.webView2.version)
    Write-Output 'Would put the two signed tablet apps in the setup file.'
    Write-Output 'Would build the windowless KidsGalaxyHidden.exe launcher.'
    Write-Output "Would stage files in $stageDir"
    Write-Output "Would write KidsGalaxyServer-Setup.exe to $OutputDir"
    Write-Output 'Would write a SHA-256 checksum beside the setup file.'
    if ($env:KIDS_GALAXY_SIGN_PFX) {
        Write-Output 'Would sign the setup file with the certificate in KIDS_GALAXY_SIGN_PFX.'
    }
    else {
        Write-Output 'Would leave the setup file unsigned. SmartScreen may warn until a certificate is added.'
    }
    exit 0
}

if (-not $PSCmdlet.ShouldProcess($stageDir, 'Build the native Windows installer')) {
    exit 0
}

foreach ($file in $appFiles) {
    if (-not (Test-Path -LiteralPath $file)) {
        throw "The tablet app $file is missing. For a test, run: python scripts/make_stand_in_apps.py packaging/windows/apps"
    }
}

New-Item -ItemType Directory -Force -Path $downloadDir, $stageDir, $OutputDir | Out-Null

$pythonZip = Join-Path $downloadDir $pins.python.filename
$getPip = Join-Path $downloadDir $pins.getPip.filename
$winsw = Join-Path $downloadDir $pins.winsw.filename
$nginxZip = Join-Path $downloadDir $pins.nginx.filename
$opensslSetup = Join-Path $downloadDir $pins.openssl.filename
$innoSetup = Join-Path $downloadDir $pins.innoSetup.filename

Save-KidsGalaxyPinnedFile -Url $pins.python.url -Destination $pythonZip -Sha256 $pins.python.sha256
Save-KidsGalaxyPinnedFile -Url $pins.getPip.url -Destination $getPip -Sha256 $pins.getPip.sha256
Save-KidsGalaxyPinnedFile -Url $pins.winsw.url -Destination $winsw -Sha256 $pins.winsw.sha256
Save-KidsGalaxyPinnedFile -Url $pins.nginx.url -Destination $nginxZip -Sha256 $pins.nginx.sha256
Save-KidsGalaxyPinnedFile -Url $pins.openssl.url -Destination $opensslSetup -Sha256 $pins.openssl.sha256

$pythonDir = Join-Path $stageDir 'python'
$houstonDir = Join-Path $stageDir 'houston'
$nginxDir = Join-Path $stageDir 'nginx'
$opensslDir = Join-Path $stageDir 'openssl'
$serviceDir = Join-Path $stageDir 'service'
$scriptDir = Join-Path $stageDir 'scripts'
$hostDir = Join-Path $stageDir 'host'
$appStage = Join-Path $stageDir 'apps'

if (Test-Path -LiteralPath $stageDir) {
    Get-ChildItem -LiteralPath $stageDir -Force | Remove-Item -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $pythonDir, $houstonDir, $nginxDir, $opensslDir, $serviceDir, $scriptDir, $hostDir, $appStage | Out-Null
Copy-Item -LiteralPath $appFiles -Destination $appStage -Force

Expand-Archive -LiteralPath $pythonZip -DestinationPath $pythonDir -Force
$pth = Get-ChildItem -LiteralPath $pythonDir -Filter 'python*._pth' | Select-Object -First 1
if (-not $pth) {
    throw 'The embeddable Python package did not contain a ._pth file.'
}
@(
    'python312.zip'
    '.'
    'Lib\site-packages'
    'import site'
) | Set-Content -LiteralPath $pth.FullName -Encoding ascii

$pythonExe = Join-Path $pythonDir 'python.exe'
& $pythonExe $getPip --no-warn-script-location
if ($LASTEXITCODE -ne 0) {
    throw 'get-pip.py failed.'
}
$requirements = Join-Path $RepoRoot 'houston\requirements.txt'
& $pythonExe -m pip install --no-warn-script-location -r $requirements
if ($LASTEXITCODE -ne 0) {
    throw 'Installing Houston dependencies failed.'
}

Copy-KidsGalaxyHoustonSource -Source (Join-Path $RepoRoot 'houston') -Destination $houstonDir

$nginxExtract = Join-Path $downloadDir 'nginx-extract'
if (Test-Path -LiteralPath $nginxExtract) {
    Remove-Item -LiteralPath $nginxExtract -Recurse -Force
}
Expand-Archive -LiteralPath $nginxZip -DestinationPath $nginxExtract -Force
$nginxRoot = Get-ChildItem -LiteralPath $nginxExtract -Directory | Select-Object -First 1
Copy-Item -Path (Join-Path $nginxRoot.FullName '*') -Destination $nginxDir -Recurse -Force

$opensslStage = Join-Path $downloadDir 'openssl-install'
if (Test-Path -LiteralPath $opensslStage) {
    Remove-Item -LiteralPath $opensslStage -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $opensslStage | Out-Null
$opensslArgs = @('/VERYSILENT', '/NORESTART', '/SP-', "/DIR=`"$opensslStage`"")
$opensslProc = Start-Process -FilePath $opensslSetup -ArgumentList $opensslArgs -Wait -PassThru
if ($opensslProc.ExitCode -ne 0) {
    throw "OpenSSL silent install failed with exit code $($opensslProc.ExitCode)."
}
$opensslExe = Get-ChildItem -LiteralPath $opensslStage -Filter 'openssl.exe' -Recurse | Select-Object -First 1
if (-not $opensslExe) {
    throw 'The OpenSSL package did not contain openssl.exe.'
}
Copy-Item -LiteralPath $opensslExe.FullName -Destination (Join-Path $opensslDir 'openssl.exe') -Force
Get-ChildItem -LiteralPath $opensslExe.DirectoryName -Filter '*.dll' | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $opensslDir $_.Name) -Force
}
$opensslCnf = Join-Path $packaging 'openssl.cnf'
if (-not (Test-Path -LiteralPath $opensslCnf)) {
    throw 'The reviewed Houston openssl.cnf is missing from packaging/windows.'
}
Copy-Item -LiteralPath $opensslCnf -Destination (Join-Path $opensslDir 'openssl.cnf') -Force

Copy-Item -LiteralPath $winsw -Destination (Join-Path $serviceDir 'KidsGalaxyHouston.exe') -Force
Copy-Item -LiteralPath $winsw -Destination (Join-Path $serviceDir 'KidsGalaxyGateway.exe') -Force
Copy-Item -LiteralPath (Join-Path $packaging 'KidsGalaxyHouston.xml') -Destination (Join-Path $stageDir 'KidsGalaxyHouston.xml') -Force
Copy-Item -LiteralPath (Join-Path $packaging 'KidsGalaxyGateway.xml') -Destination (Join-Path $stageDir 'KidsGalaxyGateway.xml') -Force
Copy-Item -LiteralPath (Join-Path $packaging 'nginx-kids-galaxy.conf') -Destination (Join-Path $stageDir 'nginx-kids-galaxy.conf') -Force

$windowsScripts = Join-Path $RepoRoot 'scripts\windows'
@(
    'kids-galaxy-houston-common.ps1',
    'kids-galaxy-houston-certs.ps1',
    'kids-galaxy-houston-firewall.ps1',
    'kids-galaxy-houston-install.ps1',
    'kids-galaxy-houston-uninstall.ps1',
    'kids-galaxy-houston-open-setup.ps1',
    'kids-galaxy-houston-enroll.ps1',
    'kids-galaxy-houston-forget-pin.ps1',
    'kids-galaxy-houston-open-wall.ps1',
    'kids-galaxy-houston-open-manager.ps1',
    'kids-galaxy-houston-status.ps1',
    'kids-galaxy-houston-start.ps1',
    'kids-galaxy-houston-stop.ps1',
    'kids-galaxy-houston-tray.ps1',
    'kids-galaxy-houston-acl.ps1'
) | ForEach-Object {
    Copy-Item -LiteralPath (Join-Path $windowsScripts $_) -Destination (Join-Path $scriptDir $_) -Force
}

Get-ChildItem -LiteralPath $scriptDir -Filter '*.ps1' -File | ForEach-Object {
    $bytes = [System.IO.File]::ReadAllBytes($_.FullName)
    $hasBom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
    $offset = if ($hasBom) { 3 } else { 0 }
    $text = [System.Text.Encoding]::UTF8.GetString($bytes, $offset, $bytes.Length - $offset)
    $nonAscii = $false
    foreach ($ch in $text.ToCharArray()) {
        if ([int]$ch -gt 127) {
            $nonAscii = $true
            break
        }
    }
    if ($nonAscii -and -not $hasBom) {
        throw "$($_.Name) has French text and no UTF-8 BOM. Windows PowerShell 5.1 would misread the accents."
    }
}

$hostProject = Join-Path $packaging 'setup-host\KidsGalaxySetupHost.csproj'
$hiddenProject = Join-Path $packaging 'hidden-host\KidsGalaxyHidden.csproj'
$dotnet = Get-Command dotnet -ErrorAction SilentlyContinue
if (-not $dotnet) {
    throw 'dotnet is required to build the windowless KidsGalaxyHidden.exe launcher.'
}
if (-not (Test-Path -LiteralPath $hiddenProject)) {
    throw 'The windowless KidsGalaxyHidden project is missing.'
}
$hiddenPublish = Join-Path $downloadDir 'hidden-publish'
if (Test-Path -LiteralPath $hiddenPublish) {
    Remove-Item -LiteralPath $hiddenPublish -Recurse -Force
}
& $dotnet.Source publish $hiddenProject -c Release -o $hiddenPublish --nologo
if ($LASTEXITCODE -ne 0) {
    throw 'The windowless KidsGalaxyHidden.exe launcher did not build.'
}
$hiddenExe = Join-Path $hiddenPublish 'KidsGalaxyHidden.exe'
if (-not (Test-Path -LiteralPath $hiddenExe)) {
    throw 'KidsGalaxyHidden.exe was not produced.'
}
Copy-Item -LiteralPath $hiddenExe -Destination (Join-Path $hostDir 'KidsGalaxyHidden.exe') -Force
if (Test-Path -LiteralPath $hostProject) {
    $setupPublish = Join-Path $downloadDir 'setup-host-publish'
    if (Test-Path -LiteralPath $setupPublish) {
        Remove-Item -LiteralPath $setupPublish -Recurse -Force
    }
    & $dotnet.Source publish $hostProject -c Release -o $setupPublish --nologo
    if ($LASTEXITCODE -ne 0) {
        throw 'The WebView2 setup window did not build.'
    }
    Copy-Item -Path (Join-Path $setupPublish '*') -Destination $hostDir -Recurse -Force
}
else {
    Write-Output 'The WebView2 setup window was skipped. The wizard still opens in a browser.'
}

$isccCandidates = @(
    (Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'),
    (Join-Path $env:ProgramFiles 'Inno Setup 6\ISCC.exe')
)
$iscc = $isccCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $iscc) {
    Save-KidsGalaxyPinnedFile -Url $pins.innoSetup.url -Destination $innoSetup -Sha256 $pins.innoSetup.sha256
    $innoProc = Start-Process -FilePath $innoSetup -ArgumentList @('/VERYSILENT', '/NORESTART', '/SP-') -Wait -PassThru
    if ($innoProc.ExitCode -ne 0) {
        throw "Inno Setup silent install failed with exit code $($innoProc.ExitCode)."
    }
    $iscc = $isccCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
}
if (-not $iscc) {
    throw 'ISCC.exe was not found after installing Inno Setup.'
}

Copy-Item -LiteralPath (Join-Path $packaging 'kids-galaxy.ico') -Destination (Join-Path $hostDir 'kids-galaxy.ico') -Force

$iss = Join-Path $packaging 'KidsGalaxyServer.iss'
& $iscc "/O$OutputDir" $iss
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compile failed with exit code $LASTEXITCODE."
}

$setup = Join-Path $OutputDir 'KidsGalaxyServer-Setup.exe'
if (-not (Test-Path -LiteralPath $setup)) {
    throw 'KidsGalaxyServer-Setup.exe was not produced.'
}

$signCert = $env:KIDS_GALAXY_SIGN_PFX
if ($signCert) {
    $signTool = Get-Command signtool.exe -ErrorAction SilentlyContinue
    if (-not $signTool) {
        throw 'signtool.exe was not found. Install the Windows SDK, or leave KIDS_GALAXY_SIGN_PFX empty.'
    }
    $signArgs = @('sign', '/fd', 'SHA256', '/td', 'SHA256', '/tr', 'http://timestamp.digicert.com', '/f', $signCert)
    if ($env:KIDS_GALAXY_SIGN_PASSWORD) {
        $signArgs += @('/p', $env:KIDS_GALAXY_SIGN_PASSWORD)
    }
    $signArgs += $setup
    & $signTool.Source @signArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'Signing KidsGalaxyServer-Setup.exe failed.'
    }
}

$hash = (Get-FileHash -LiteralPath $setup -Algorithm SHA256).Hash.ToLowerInvariant()
$checksum = Join-Path $OutputDir 'KidsGalaxyServer-Setup.exe.sha256'
Set-Content -LiteralPath $checksum -Value "$hash  KidsGalaxyServer-Setup.exe" -Encoding ascii
Write-Output "Wrote $setup"
Write-Output "SHA-256 $hash"
