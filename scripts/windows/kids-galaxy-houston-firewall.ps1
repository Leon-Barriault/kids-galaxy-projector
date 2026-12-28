# Private-profile firewall rules for the native Houston room.
# Tablets use TCP 8443. Discovery uses UDP 5353.
# Public and Domain profiles stay closed. Uninstall removes only these rules.
#Requires -Version 5.1

[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch]$Remove
)

$ErrorActionPreference = 'Stop'

$Rules = @(
    @{
        Name     = 'KidsGalaxy-TabletDoor'
        Display  = 'Kids Galaxy tablet door'
        Protocol = 'TCP'
        Port     = 8443
    },
    @{
        Name     = 'KidsGalaxy-FindRoom'
        Display  = 'Kids Galaxy find room'
        Protocol = 'UDP'
        Port     = 5353
    }
)

function Remove-KidsGalaxyNativeRule {
    param([string]$Name)
    $existing = Get-NetFirewallRule -Name $Name -ErrorAction SilentlyContinue
    if ($existing) {
        if ($PSCmdlet.ShouldProcess($Name, 'Remove firewall rule')) {
            Remove-NetFirewallRule -Name $Name
            Write-Output "Removed $Name."
        }
    }
    else {
        Write-Output "$Name was already gone."
    }
}

if ($Remove) {
    foreach ($rule in $Rules) {
        Remove-KidsGalaxyNativeRule -Name $rule.Name
    }
    Write-Output 'The native Houston firewall rules are gone.'
    exit 0
}

foreach ($rule in $Rules) {
    $existing = Get-NetFirewallRule -Name $rule.Name -ErrorAction SilentlyContinue
    if ($existing) {
        if ($PSCmdlet.ShouldProcess($rule.Name, 'Keep Private firewall rule')) {
            Set-NetFirewallRule -Name $rule.Name -Enabled True -Profile Private -Action Allow -Direction Inbound -RemoteAddress LocalSubnet | Out-Null
            Write-Output "Left $($rule.Name) in place for port $($rule.Port)."
        }
        continue
    }
    if ($PSCmdlet.ShouldProcess($rule.Name, 'Add Private firewall rule')) {
        New-NetFirewallRule `
            -Name $rule.Name `
            -DisplayName $rule.Display `
            -Direction Inbound `
            -Action Allow `
            -Protocol $rule.Protocol `
            -LocalPort $rule.Port `
            -RemoteAddress LocalSubnet `
            -Profile Private | Out-Null
        Write-Output "Added $($rule.Name) on port $($rule.Port) for the Private profile."
    }
}

Write-Output 'The galaxy firewall rules are in place for the Private profile.'
Write-Output 'Public and Domain profiles stay closed.'
