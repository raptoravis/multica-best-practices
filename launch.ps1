param(
    [ValidateSet('dry-run', 'run')]
    [string]$Mode = 'dry-run',

    [ValidateSet('software-development-reviewed', 'software-development', 'bug-fix')]
    [string]$Starter = 'software-development'
)

Push-Location -LiteralPath (Join-Path $PSScriptRoot 'scripts/multica-sync') -ErrorAction Stop
try {
    $localConfigPath = Join-Path (Get-Location) 'config.local.json'
    if (Test-Path -LiteralPath $localConfigPath) {
        $localConfig = Get-Content -LiteralPath $localConfigPath -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
        if (-not $env:MULTICA_API_TOKEN -and $localConfig.api_token) {
            $env:MULTICA_API_TOKEN = $localConfig.api_token
        }
    }
    $pythonArgs = @('bootstrap_squad.py', '--config', 'squad-bootstrap.example.json')
    $pythonArgs += @('--starter', $Starter.ToLowerInvariant())
    if ($Mode -eq 'dry-run') {
        $pythonArgs += '--dry-run'
    }
    python @pythonArgs
} finally {
    Pop-Location
}
