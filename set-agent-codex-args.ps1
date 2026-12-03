#requires -Version 7.3
[CmdletBinding()]
param(
    [string]$CliPath = $env:MULTICA_CLI_PATH,
    [string]$WorkspaceId = 'a0cd8742-7ec3-472d-8d76-9c1352f45ab4',
    [switch]$Apply
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PSNativeCommandArgumentPassing = 'Standard'

if ([string]::IsNullOrWhiteSpace($CliPath)) {
    $CliPath = Join-Path $env:LOCALAPPDATA 'Programs\@multicadesktop\resources\app.asar.unpacked\resources\bin\multica.exe'
}
if (-not (Test-Path -LiteralPath $CliPath -PathType Leaf)) {
    throw 'Multica CLI not found. Pass -CliPath with the full path to multica.exe.'
}
$CliPath = (Resolve-Path -LiteralPath $CliPath).Path

$agentIds = @(
    '64b80cf9-db9a-4845-87a9-bc700243bfa2' # Leader
    '6f8f1f21-fff6-4090-a05e-92595b7cd7c3' # ProductManager
    '200227ae-afa8-4633-912b-65b7e1807a2e' # Architect
    '6844d2d3-d09b-4ff6-a467-41fb00735951' # Designer
    '9a367d51-28ad-4a5e-8738-b3ccfd285fb6' # FrontendDev
    'f4a72482-a46d-43e1-9117-be090f5b6281' # BackendDev
    '0a930261-cfda-41c4-bc87-1371d4a9c70d' # Tester
    'e1488890-27d9-4a2f-b3db-9ab092c169ff' # DevOps
    '1ad05155-ae20-48ed-8f85-985b24372194' # Reviewer
    '1825ad19-04b3-4f1b-880c-ea199c7bb372' # ProductReviewer
    'cd647ae0-4daa-4c02-8993-c52cb1bb484f' # ArchReviewer
    '1e4c6017-6756-482f-ad6c-973f5e4d4c24' # DesignReviewer
    '45c518e5-d561-4172-8f8b-52b5f98caaf3' # FrontendReviewer
    '607c90c5-15a4-463d-ae6a-dd61a91fd097' # BackendReviewer
    '0a05c2e6-f134-477d-94fb-cecc2f18e829' # TestReviewer
)
$wantedArgv = @(
    '-c'
    'sandbox_mode="danger-full-access"'
    '-c'
    'approval_policy="never"'
)
$wantedJson = ConvertTo-Json -InputObject $wantedArgv -Compress

function Invoke-MulticaJson {
    param([Parameter(Mandatory)][string[]]$CliArgs)

    # Capture stdout directly as UTF-8. ArgumentList handles Windows quoting.
    # Consume both pipes concurrently to avoid a full stderr pipe blocking stdout.
    $startInfo = [System.Diagnostics.ProcessStartInfo]::new()
    $startInfo.FileName = $CliPath
    $startInfo.UseShellExecute = $false
    $startInfo.CreateNoWindow = $true
    $startInfo.RedirectStandardOutput = $true
    $startInfo.RedirectStandardError = $true
    $startInfo.StandardOutputEncoding = [System.Text.UTF8Encoding]::new($false, $true)
    $startInfo.StandardErrorEncoding = [System.Text.Encoding]::UTF8
    foreach ($value in (@('--workspace-id', $WorkspaceId) + $CliArgs)) {
        $startInfo.ArgumentList.Add($value)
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
        $commandExitCode = $nativeProcess.ExitCode
        if ($commandExitCode -ne 0) {
            throw "Multica failed (exit $commandExitCode): $($CliArgs -join ' ')`n$($stderrText.Trim())"
        }
        if (-not [string]::IsNullOrWhiteSpace($stderrText)) {
            Write-Warning $stderrText.Trim()
        }
        if ([string]::IsNullOrWhiteSpace($jsonText)) {
            throw 'Multica returned empty stdout instead of JSON.'
        }
        try {
            ConvertFrom-Json -InputObject $jsonText -NoEnumerate -ErrorAction Stop
        }
        catch {
            # Do not print/save raw agent records: human-visible records can
            # contain secret MCP configuration. Preserve only parser metadata.
            throw "Multica stdout is not valid JSON ($($jsonText.Length) characters). Command: $($CliArgs[0..2] -join ' '). Details: $($_.Exception.Message)"
        }
    }
    finally {
        $nativeProcess.Dispose()
    }
}

function Get-AgentRecord {
    param([Parameter(Mandatory)][string]$AgentId)

    $record = Invoke-MulticaJson -CliArgs @('agent', 'get', $AgentId, '--output', 'json')
    foreach ($field in @('id', 'name', 'custom_args')) {
        if ($null -eq $record.PSObject.Properties[$field]) {
            throw "Agent response is missing '$field': $AgentId"
        }
    }
    if ($record.id -cne $AgentId) {
        throw "Agent ID mismatch: $AgentId"
    }
    if ($null -ne $record.custom_args -and $record.custom_args -isnot [array]) {
        throw "custom_args is not an array: $($record.name)"
    }
    foreach ($item in $record.custom_args) {
        if ($item -isnot [string]) {
            throw "custom_args contains a non-string value: $($record.name)"
        }
    }
    $record
}

function Get-AgentArgsJson {
    param([Parameter(Mandatory)]$Record)
    $values = if ($null -eq $Record.custom_args) { @() } else { @($Record.custom_args) }
    ConvertTo-Json -InputObject @($values) -Compress
}

# Read every target before any write. Do not overwrite unrelated existing args.
$snapshots = @(
    foreach ($agentId in $agentIds) {
        $record = Get-AgentRecord -AgentId $agentId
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

if (-not $Apply) {
    Write-Host "Preflight passed: $($snapshots.Count)/15. No configuration was changed."
    Write-Host 'Run this script again with -Apply to save and verify the parameters.'
    return
}

$backupPath = Join-Path (Get-Location).Path ("agent-args-backup-{0}-{1}.json" -f (Get-Date -Format 'yyyyMMdd-HHmmss'), ([guid]::NewGuid().ToString('N')))
$snapshots | Select-Object id, name, custom_args |
    ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $backupPath -Encoding utf8
Write-Host "Backup: $backupPath"

$verified = 0
foreach ($snapshot in $snapshots) {
    # Detect changes made after the initial preflight before replacing args.
    $fresh = Get-AgentRecord -AgentId $snapshot.id
    $freshJson = Get-AgentArgsJson -Record $fresh
    if ($freshJson -cne $snapshot.original_json -and $freshJson -cne $wantedJson) {
        throw "Concurrent argument change detected: $($snapshot.name). Stopped after $verified verified agents."
    }
    if ($freshJson -cne $wantedJson) {
        $null = Invoke-MulticaJson -CliArgs @(
            'agent', 'update', $snapshot.id,
            '--custom-args', $wantedJson, '--output', 'json'
        )
    }
    $saved = Get-AgentRecord -AgentId $snapshot.id
    if ((Get-AgentArgsJson -Record $saved) -cne $wantedJson) {
        throw "Read-back verification failed: $($snapshot.name)"
    }
    $verified++
    Write-Host "Saved and verified: $($snapshot.name)"
}
Write-Host "Complete: $verified/15 agents saved and verified."
