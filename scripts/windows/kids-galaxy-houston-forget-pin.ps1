# Forget the PIN of the manager page. The next person who opens the page chooses a new one.
# Houston keeps running, and open manager pages lock. Planets stay.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    # From the Start menu: no window can show the text of this script.
    [switch]$Show
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'kids-galaxy-houston-common.ps1')

$pinFile = Join-Path (Get-KidsGalaxyDataRoot) 'state\manager-page.json'
if ($WhatIfPreference) {
    Write-Output "Would remove $pinFile."
    exit 0
}

# Without administrator rights this start changes nothing. The one that Windows allows does.
if (-not (Request-KidsGalaxyAdministrator -ScriptPath $PSCommandPath -Show:$Show)) {
    exit 1
}

$result = 0
$told = Get-KidsGalaxyText `
    -English 'The PIN is forgotten. Open the manager page now and choose a new one, before someone else does.' `
    -French 'Le NIP est oublié. Ouvrez maintenant la page de gestion et choisissez-en un nouveau, avant quelqu''un d''autre.'
try {
    if (Test-Path -LiteralPath $pinFile) {
        Remove-Item -LiteralPath $pinFile -Force
    }
}
catch {
    $result = 1
    $told = (Get-KidsGalaxyText `
            -English 'The PIN could not be removed. It is still the same.' `
            -French 'Le NIP n''a pas pu être retiré. Il est toujours le même.') + "`n$($_.Exception.Message)"
}
Write-Output $told
if ($Show) {
    [void](Show-KidsGalaxyBox -Text $told)
}
exit $result
