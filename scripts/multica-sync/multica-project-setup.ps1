<#
.SYNOPSIS
Preview, create or check local product-repo context without executing project code.
.DESCRIPTION
Default dry-run is read-only. Run exclusively creates a missing MULTICA.md; existing
files are never overwritten. Check returns 2 while execution readiness is BLOCKED.
Commands are recorded as text only. Platform connectivity and actual per-role host
skill isolation always require independent verification.
#>
param(
    [Parameter(Mandatory = $true)][string]$Repo,
    [ValidateSet('dry-run', 'run', 'check')][string]$Mode = 'dry-run',
    [ValidateSet('zh_CN', 'en_US')][string]$Language = 'zh_CN',
    [ValidateSet('text', 'json')][string]$Output = 'text',
    [string]$PythonPath = 'python',
    [string]$Layout,
    [string]$UnitTestCommand,
    [string]$InstallCommand,
    [string]$LintCommand,
    [string]$BuildCommand,
    [string]$E2ECommand,
    [string]$UiTestPath,
    [string]$ApiTestPath,
    [ValidateSet('jira', 'confluence', 'jenkins', 'apifox', 'figma', 'knowledge-base')]
    [string[]]$Platforms = @()
)

$setupArgs = @((Join-Path $PSScriptRoot 'project_setup.py'),
    '--repo', $Repo, '--mode', $Mode, '--language', $Language, '--output', $Output)
foreach ($pair in @(@('--layout', $Layout), @('--unit-test-command', $UnitTestCommand),
                    @('--install-command', $InstallCommand), @('--lint-command', $LintCommand),
                    @('--build-command', $BuildCommand), @('--e2e-command', $E2ECommand),
                    @('--ui-test-path', $UiTestPath), @('--api-test-path', $ApiTestPath))) {
    if ($PSBoundParameters.ContainsKey((@{
        '--layout' = 'Layout'; '--unit-test-command' = 'UnitTestCommand'
        '--install-command' = 'InstallCommand'; '--lint-command' = 'LintCommand'
        '--build-command' = 'BuildCommand'; '--e2e-command' = 'E2ECommand'
        '--ui-test-path' = 'UiTestPath'; '--api-test-path' = 'ApiTestPath'
    })[$pair[0]])) {
        # --option=value preserves values beginning with '-' through argparse.
        $setupArgs += ($pair[0] + '=' + $pair[1])
    }
}
foreach ($platform in $Platforms) { $setupArgs += @('--platform', $platform) }
try {
    & $PythonPath @setupArgs
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} catch {
    Write-Error 'Could not run Python. Use -PythonPath with a Python 3.9+ executable.'
    exit 1
}
