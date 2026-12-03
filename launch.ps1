param(
    [ValidateSet('dry-run', 'run')]
    [string]$Mode = 'dry-run'
)

Push-Location -LiteralPath (Join-Path $PSScriptRoot 'scripts/multica-sync') -ErrorAction Stop
try {
    $env:MULTICA_API_TOKEN = "mul_ae946cd151037e8a78c9947e7788f3a29ad2efa0"                           # 你的 API Token
    $env:MULTICA_API_URL   = "https://api.multica.ai"  # 你的 Multica 地址

    $pythonArgs = @('bootstrap_squad.py', '--workspace', 'dokiworlds', '--config', 'squad-bootstrap.example.json')
    if ($Mode -eq 'dry-run') {
        $pythonArgs += '--dry-run'
    }
    python @pythonArgs
} finally {
    Pop-Location
}
