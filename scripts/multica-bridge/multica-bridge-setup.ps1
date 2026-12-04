<#
.SYNOPSIS
Select workspaces and a Squad interactively, or supply workspace UUIDs.
.DESCRIPTION
Bootstrap in the private workspace first. Member/Squad accept exact names or UUIDs;
Starter selects a workflow. The platform routes Squad work to its Leader with Squad
Instructions. Agent is legacy explicit direct mode, incompatible with Squad/Starter.
Setup saves fixed IDs and performs no remote writes.
#>
param(
    [string]$TeamWorkspace,
    [string]$PrivateWorkspace,
    [string]$Member,
    [string]$Agent,
    [string]$Squad,
    [switch]$Interactive,
    [ValidateSet('software-development', 'software-development-reviewed', 'bug-fix')][string]$Starter,
    [string]$Label = 'private-agent',
    [ValidateRange(1, 86400)][int]$PollSeconds = 15,
    [string]$Config = (Join-Path $PSScriptRoot 'config.local.json'),
    [string]$CliPath = $env:MULTICA_CLI_PATH,
    [string]$PythonPath = 'python'
)

$bridgeArgs = @((Join-Path $PSScriptRoot 'bridge.py'), 'setup',
    '--config', $Config, '--label', $Label, '--poll-seconds', [string]$PollSeconds)
if ($Interactive) { $bridgeArgs += '--interactive' }
foreach ($pair in @(@('--team-workspace', $TeamWorkspace), @('--private-workspace', $PrivateWorkspace),
                    @('--member', $Member), @('--agent', $Agent), @('--squad', $Squad),
                    @('--starter', $Starter), @('--cli-path', $CliPath))) {
    if (-not [string]::IsNullOrWhiteSpace($pair[1])) { $bridgeArgs += $pair }
}
try {
    & $PythonPath @bridgeArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} catch {
    Write-Error 'Could not run Python. Use -PythonPath with a Python 3.9+ executable.'
    exit 1
}
