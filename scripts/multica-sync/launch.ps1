param(
    [ValidateSet('dry-run', 'run')]
    [string]$Mode = 'dry-run',

    [ValidateSet('software-development-reviewed', 'software-development', 'bug-fix')]
    [string]$Starter = 'software-development',

    [string]$Agent,
    [string]$CliPath = $env:MULTICA_CLI_PATH,
    [string]$PythonPath = 'python',
    [string]$Runtime
)

$WorkspaceId = ''
function Invoke-MulticaJson {
    param([Parameter(Mandatory)][string[]]$CliArgs)

    # Keep JSON quotes intact and read both UTF-8 pipes without deadlocking.
    $startInfo = [System.Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = $CliPath
    if ($env:MULTICA_API_TOKEN) { $startInfo.EnvironmentVariables['MULTICA_TOKEN'] = $env:MULTICA_API_TOKEN }
    if ($MulticaServerUrl) { $startInfo.EnvironmentVariables['MULTICA_SERVER_URL'] = $MulticaServerUrl }
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.StandardOutputEncoding = [System.Text.UTF8Encoding]::new($false, $true)
    $startInfo.StandardErrorEncoding = [System.Text.Encoding]::UTF8
    $prefix = if ($WorkspaceId) { @('--workspace-id', $WorkspaceId) } else { @() }
    if ($PSVersionTable.PSVersion -ge [version]'7.3') {
        foreach ($value in ($prefix + $CliArgs)) { $startInfo.ArgumentList.Add($value) }
    } else {
        # Windows PowerShell only uses the fixed workspace/get lookup; Codex requires 7.3+.
        $startInfo.Arguments = ($prefix + $CliArgs) -join ' '
    }
    $nativeProcess = [System.Diagnostics.Process]::new()
    $nativeProcess.StartInfo = $startInfo
    try {
        $null = $nativeProcess.Start()
        $stdoutTask = $nativeProcess.StandardOutput.ReadToEndAsync()
        $stderrTask = $nativeProcess.StandardError.ReadToEndAsync()
        $nativeProcess.WaitForExit()
        $jsonText = $stdoutTask.GetAwaiter().GetResult()
        $stderrText = $stderrTask.GetAwaiter().GetResult()
        if ($nativeProcess.ExitCode -ne 0) {
            throw "Multica failed (exit $($nativeProcess.ExitCode)): $($CliArgs -join ' ')`n$($stderrText.Trim())"
        }
        if (-not [string]::IsNullOrWhiteSpace($stderrText)) { Write-Warning $stderrText.Trim() }
        if ([string]::IsNullOrWhiteSpace($jsonText)) { throw 'Multica returned empty stdout instead of JSON.' }
        try {
            if ($PSVersionTable.PSVersion -lt [version]'7.3') {
                return ,(ConvertFrom-Json -InputObject $jsonText -ErrorAction Stop)
            }
            return ,(ConvertFrom-Json -InputObject $jsonText -NoEnumerate -ErrorAction Stop)
        }
        catch {
            # Parser diagnostics may include raw records and secret MCP settings.
            throw "Multica stdout is not valid JSON ($($jsonText.Length) characters)."
        }
    }
    finally { $nativeProcess.Dispose() }
}

function Get-AgentRecord {
    param([Parameter(Mandatory)][string]$AgentId)

    $record = Invoke-MulticaJson -CliArgs @('agent', 'get', $AgentId, '--output', 'json')
    foreach ($field in @('id', 'name', 'custom_args', 'workspace_id', 'runtime_id')) {
        if ($null -eq $record.PSObject.Properties[$field]) { throw "Agent response is missing '$field': $AgentId" }
    }
    if ($record.id -cne $AgentId -or $record.workspace_id -cne $WorkspaceId -or $record.runtime_id -notin $codexRuntimeIds) {
        throw "Agent identity, workspace or Codex runtime changed: $AgentId"
    }
    if ($null -ne $record.custom_args -and $record.custom_args -isnot [array]) {
        throw "custom_args is not an array: $($record.name)"
    }
    foreach ($item in $record.custom_args) {
        if ($item -isnot [string]) { throw "custom_args contains a non-string value: $($record.name)" }
    }
    $record
}

function Get-AgentArgsJson {
    param([Parameter(Mandatory)]$Record)
    $values = @()
    if ($null -ne $Record.custom_args) { $values = @($Record.custom_args) }
    ConvertTo-Json -InputObject @($values) -Compress
}

Push-Location -LiteralPath $PSScriptRoot -ErrorAction Stop
try {
    $localConfig = $null
    $localConfigPath = Join-Path (Get-Location) 'config.local.json'
    if (Test-Path -LiteralPath $localConfigPath) {
        $localConfig = Get-Content -LiteralPath $localConfigPath -Raw -Encoding UTF8 -ErrorAction Stop | ConvertFrom-Json -ErrorAction Stop
        if (-not $env:MULTICA_API_TOKEN -and $localConfig.api_token) {
            $env:MULTICA_API_TOKEN = $localConfig.api_token
        }
    }
    $MulticaServerUrl = $env:MULTICA_API_URL
    if ([string]::IsNullOrWhiteSpace($MulticaServerUrl) -and $localConfig) { $MulticaServerUrl = [string]$localConfig.base_url }
    if ($Agent -eq 'codex' -and ([string]::IsNullOrWhiteSpace($MulticaServerUrl) -or [string]::IsNullOrWhiteSpace($env:MULTICA_API_TOKEN))) {
        throw 'Codex setup requires API URL and API token from the environment or config.local.json.'
    }
    if ($Agent -eq 'codex' -and $PSVersionTable.PSVersion -lt [version]'7.3') {
        throw 'Codex argument setup requires PowerShell 7.3 or newer. Run this script with pwsh.'
    }
    if ([string]::IsNullOrWhiteSpace($CliPath)) {
        $command = Get-Command multica -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
        $CliPath = if ($command) { $command.Source } else {
            Join-Path $env:LOCALAPPDATA 'Programs\@multicadesktop\resources\app.asar.unpacked\resources\bin\multica.exe'
        }
    }
    if (-not (Test-Path -LiteralPath $CliPath -PathType Leaf)) {
        throw 'Multica CLI not found. Pass -CliPath with the full path to multica.exe.'
    }
    $CliPath = (Resolve-Path -LiteralPath $CliPath).Path
    $workspace = Invoke-MulticaJson -CliArgs @('workspace', 'get', '--output', 'json')
    $parsedWorkspaceId = [guid]::Empty
    if (-not [guid]::TryParse([string]$workspace.id, [ref]$parsedWorkspaceId) -or $parsedWorkspaceId -eq [guid]::Empty) {
        throw 'No valid default workspace returned. Run scripts/multica-login.ps1 -wks-slug <slug> first.'
    }
    $WorkspaceId = $parsedWorkspaceId.ToString()
    Write-Host "Workspace: $($workspace.slug) ($WorkspaceId)"
    $pythonArgs = @('bootstrap_squad.py', '--config', 'squad-bootstrap.example.json')
    $pythonArgs += @('--workspace', $WorkspaceId)
    $pythonArgs += @('--starter', $Starter.ToLowerInvariant())
    if (-not [string]::IsNullOrWhiteSpace($Runtime)) { $pythonArgs += @('--runtime', $Runtime) }
    if ($Mode -eq 'dry-run') {
        $pythonArgs += '--dry-run'
    }
    & $PythonPath @pythonArgs
    if ($LASTEXITCODE -ne 0) { throw "Bootstrap failed (exit code: $LASTEXITCODE)" }
    if ($Agent -ne 'codex') { return }

    $runtimes = Invoke-MulticaJson -CliArgs @('runtime', 'list', '--output', 'json')
    $listedAgents = Invoke-MulticaJson -CliArgs @('agent', 'list', '--output', 'json')
    if ($runtimes -isnot [array] -or $listedAgents -isnot [array]) { throw 'Expected runtime and agent lists as JSON arrays.' }
    $codexRuntimeIds = @($runtimes | Where-Object { $_.provider -eq 'codex' } | Select-Object -ExpandProperty id)
    $agentIds = @($listedAgents | Where-Object { $_.runtime_id -in $codexRuntimeIds } | Select-Object -ExpandProperty id -Unique)
    if ($agentIds.Count -eq 0) {
        Write-Host 'No Codex agents found in the selected workspace. No agent arguments changed.'
        return
    }
    $wantedArgv = @('-c', 'sandbox_mode="danger-full-access"', '-c', 'approval_policy="never"')
    $wantedJson = ConvertTo-Json -InputObject $wantedArgv -Compress

    # Read all targets before starting writes; never overwrite unrelated arguments.
    $snapshots = @(
        foreach ($agentId in $agentIds) {
            $record = Get-AgentRecord -AgentId $agentId
            # The separately owned interface keeps its isolation/runtime args.
            if ($record.instructions -is [string] -and $record.instructions.Contains('MULTICA_BRIDGE_INTERFACE_V1')) {
                Write-Host 'Preserved owned bridge interface runtime arguments.'
                continue
            }
            $currentJson = Get-AgentArgsJson -Record $record
            if ($currentJson -cne '[]' -and $currentJson -cne $wantedJson) {
                throw "Existing custom args need manual merging: $($record.name). No writes started."
            }
            [pscustomobject]@{
                id = $record.id
                name = $record.name
                custom_args = $record.custom_args
                original_json = $currentJson
            }
            Write-Host "Checked: $($record.name)"
        }
    )
    if ($Mode -eq 'dry-run') {
        Write-Host "Preflight passed: $($snapshots.Count) Codex agents. Dry-run: no arguments or backups written."
        return
    }
    if ($snapshots.Count -eq 0) {
        Write-Host 'No eligible Codex agent arguments to change.'
        return
    }
    $backupPath = Join-Path (Get-Location).Path ("agent-args-backup-{0}-{1}.json" -f (Get-Date -Format 'yyyyMMdd-HHmmss'), ([guid]::NewGuid().ToString('N')))
    $snapshots | Select-Object id, name, custom_args |
        ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $backupPath -Encoding utf8 -ErrorAction Stop
    Write-Host "Backup: $backupPath"

    $verified = 0
    foreach ($snapshot in $snapshots) {
        $fresh = Get-AgentRecord -AgentId $snapshot.id
        $freshJson = Get-AgentArgsJson -Record $fresh
        if ($freshJson -cne $snapshot.original_json -and $freshJson -cne $wantedJson) {
            throw "Concurrent argument change detected: $($snapshot.name). Stopped after $verified verified agents."
        }
        if ($freshJson -cne $wantedJson) {
            $null = Invoke-MulticaJson -CliArgs @('agent', 'update', $snapshot.id, '--custom-args', $wantedJson, '--output', 'json')
        }
        $saved = Get-AgentRecord -AgentId $snapshot.id
        if ((Get-AgentArgsJson -Record $saved) -cne $wantedJson) { throw "Read-back verification failed: $($snapshot.name)" }
        $verified++
        Write-Host "Saved and verified: $($snapshot.name)"
    }
    Write-Host "Complete: $verified/$($snapshots.Count) Codex agents saved and verified."
} finally {
    Pop-Location
}
