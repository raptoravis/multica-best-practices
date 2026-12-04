<#
.SYNOPSIS
Preview or run repeatable onboarding; explicit lifecycle and task opt-in commands.
.DESCRIPTION
Dry-run is read-only. No tools are installed and no global environment is changed.
Run initializes configuration only: actual host isolation and G0/G4 remain unverified.
Run automatically prompts for missing settings in a terminal; unattended runs never prompt.
#>
[CmdletBinding()]
param(
    [ValidateSet('dry-run', 'run', 'status', 'start', 'stop', 'opt-in')]
    [string]$Mode = 'dry-run',
    [string[]]$Repo,
    [string]$Workspace,
    [string]$TeamWorkspace,
    [string]$Runtime,
    [ValidateSet('software-development', 'software-development-reviewed')]
    [string]$Starter,
    [switch]$Bridge,
    [switch]$StartDaemon,
    [switch]$StartBridge,
    [ValidateSet('codex')][string]$Agent,
    [string]$CliPath,
    [string]$PythonPath,
    [string]$ApiUrl,
    [ValidateSet('zh_CN', 'en_US')][string]$Language,
    [string]$Issue
)

$wizardArgs = @((Join-Path $PSScriptRoot 'scripts/multica-sync/setup_wizard.py'), '--mode', $Mode.ToLowerInvariant(),
    '--default-api-url', 'https://api.multica.ai')
foreach ($pair in @(@('Workspace', '--workspace'), @('TeamWorkspace', '--team-workspace'),
                    @('Runtime', '--runtime'), @('Starter', '--starter'), @('Agent', '--agent'),
                    @('CliPath', '--cli-path'),
                    @('ApiUrl', '--api-url'), @('Language', '--language'), @('Issue', '--issue'))) {
    if ($PSBoundParameters.ContainsKey($pair[0])) {
        $value = [string]$PSBoundParameters[$pair[0]]
        if ($pair[0] -in @('Starter', 'Agent')) { $value = $value.ToLowerInvariant() }
        if ($pair[0] -eq 'Language') { $value = if ($value -eq 'zh_CN') { 'zh_CN' } else { 'en_US' } }
        $wizardArgs += ($pair[1] + '=' + $value)
    }
}
foreach ($path in $Repo) { $wizardArgs += ('--repo=' + $path) }
if ($PSBoundParameters.ContainsKey('Bridge')) {
    $wizardArgs += $(if ($Bridge) { '--bridge' } else { '--no-bridge' })
}
if ($StartDaemon) { $wizardArgs += '--start-daemon' }
if ($StartBridge) { $wizardArgs += '--start-bridge' }

# Resolve the actual interpreter, including py -3, without changing PATH.
$candidates = if ($PythonPath) { @(@{ Program = $PythonPath; Prefix = @() }) } else {
    @(@{ Program = 'python'; Prefix = @() }, @{ Program = 'python3'; Prefix = @() }, @{ Program = 'py'; Prefix = @('-3') })
}
$pythonExecutable = $null
foreach ($candidate in $candidates) {
    try {
        $program = $candidate.Program
        $prefix = @($candidate.Prefix)
        $probe = & $program @prefix -B -c 'import sys; print(sys.executable if sys.version_info >= (3,9) else "")' 2>$null
        if ($LASTEXITCODE -eq 0 -and $probe -and (Test-Path -LiteralPath ([string]$probe) -PathType Leaf)) {
            $pythonExecutable = [string]$probe
            break
        }
    } catch { }
}
if (-not $pythonExecutable) {
    Write-Host 'Python 3.9+ not found. Install it separately, then pass -PythonPath <executable>.'
    if ($Mode -eq 'dry-run') { exit 2 } else { exit 1 }
}
if ($PSBoundParameters.ContainsKey('PythonPath')) { $wizardArgs += ('--python-path=' + $pythonExecutable) }
& $pythonExecutable -B @wizardArgs
exit $LASTEXITCODE
