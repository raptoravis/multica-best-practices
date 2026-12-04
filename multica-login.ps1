param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [ValidateScript({ -not [string]::IsNullOrWhiteSpace($_) })]
    [string]${wks-slug}
)

multica config set server_url https://api.multica.ai
multica config set app_url https://multica.ai

multica login
if ($LASTEXITCODE -ne 0) { throw "multica login failed (exit code: $LASTEXITCODE)" }

multica workspace switch ${wks-slug}
if ($LASTEXITCODE -ne 0) { throw "multica workspace switch failed (exit code: $LASTEXITCODE)" }

multica auth status
