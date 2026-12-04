param(
    [ValidateSet('dry-run', 'once', 'run', 'start', 'stop', 'status')]
    [string]$Mode = 'dry-run',
    [string]$Config = (Join-Path $PSScriptRoot 'config.local.json'),
    [string]$CliPath = $env:MULTICA_CLI_PATH,
    [string]$PythonPath = 'python',
    [ValidateSet('text', 'json')]
    [string]$Output = 'text',
    [switch]$Pretty
)

$bridgeArgs = @((Join-Path $PSScriptRoot 'bridge.py'), $Mode.ToLowerInvariant(), '--config', $Config, '--output', $Output.ToLowerInvariant())
if ($Pretty) { $bridgeArgs += '--pretty' }
if (-not [string]::IsNullOrWhiteSpace($CliPath)) { $bridgeArgs += @('--cli-path', $CliPath) }
try {
    & $PythonPath @bridgeArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} catch {
    Write-Error 'Could not run Python. Use -PythonPath with a Python 3.9+ executable.'
    exit 1
}
