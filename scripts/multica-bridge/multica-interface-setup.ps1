<#
.SYNOPSIS
Plan or provision a private interface agent with development and bug-fix routes.
.DESCRIPTION
Default dry-run performs read-only discovery. Mode run creates or reuses only an
owned private interface agent and saves v2 local config. Bootstrap both Squads
first. Names or full UUIDs work for Member, DevelopmentSquad, FixSquad and
InterfaceAgent. Runtime defaults to the development Squad leader's runtime.
#>
param(
    [string]$TeamWorkspace,
    [string]$PrivateWorkspace,
    [string]$Member,
    [string]$DevelopmentSquad,
    [string]$FixSquad,
    [string]$InterfaceName = 'BridgeInterface',
    [string]$InterfaceAgent,
    [string]$Runtime,
    [switch]$Interactive,
    [ValidateSet('dry-run', 'run')][string]$Mode = 'dry-run',
    [ValidateSet('zh_CN', 'en_US')][string]$Language = 'zh_CN',
    [string]$Label = 'private-agent',
    [ValidateRange(1, 86400)][int]$PollSeconds = 15,
    [string]$Config = (Join-Path $PSScriptRoot 'config.local.json'),
    [string]$CliPath = $env:MULTICA_CLI_PATH,
    [string]$PythonPath = 'python'
)

$canonicalLanguage = if ($Language -eq 'zh_CN') { 'zh_CN' } else { 'en_US' }
$bridgeArgs = @((Join-Path $PSScriptRoot 'bridge.py'), 'interface-setup',
    '--config', $Config, '--setup-mode', $Mode.ToLowerInvariant(), '--language', $canonicalLanguage,
    '--interface-name', $InterfaceName, '--label', $Label, '--poll-seconds', [string]$PollSeconds)
if ($Interactive) { $bridgeArgs += '--interactive' }
foreach ($pair in @(@('--team-workspace', $TeamWorkspace), @('--private-workspace', $PrivateWorkspace),
                    @('--member', $Member), @('--development-squad', $DevelopmentSquad),
                    @('--fix-squad', $FixSquad), @('--interface-agent', $InterfaceAgent),
                    @('--runtime', $Runtime), @('--cli-path', $CliPath))) {
    if (-not [string]::IsNullOrWhiteSpace($pair[1])) { $bridgeArgs += $pair }
}
try {
    & $PythonPath @bridgeArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} catch {
    Write-Error 'Could not run Python. Use -PythonPath with a Python 3.9+ executable.'
    exit 1
}
