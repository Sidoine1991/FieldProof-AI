# Wire Linear MCP with API key (bypass OAuth).
# Called by: operator in PowerShell after creating .linear.env.
# No prior wire script. Reads LINEAR_API_KEY; writes ~/.cursor/mcp.json headers.
# User: « TROUVONS AUTRE MOYEN »
$ErrorActionPreference = "Stop"
$root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$envFile = Join-Path $root ".linear.env"
if (-not (Test-Path $envFile)) {
  Write-Error "Manque $envFile — copiez .linear.env.example et collez LINEAR_API_KEY=..."
}
$key = $null
Get-Content $envFile | ForEach-Object {
  if ($_ -match '^\s*LINEAR_API_KEY\s*=\s*(.+)\s*$') {
    $key = $Matches[1].Trim().Trim('"').Trim("'")
  }
}
if (-not $key -or $key -like 'lin_api_xxx*') {
  Write-Error "LINEAR_API_KEY invalide dans .linear.env"
}
$mcpPath = Join-Path $env:USERPROFILE ".cursor\mcp.json"
$cfg = @{
  mcpServers = @{
    linear = @{
      url = "https://mcp.linear.app/mcp"
      headers = @{
        Authorization = "Bearer $key"
      }
    }
  }
} | ConvertTo-Json -Depth 6
Set-Content -Path $mcpPath -Value $cfg -Encoding utf8
Write-Host "OK — $mcpPath mis à jour (Bearer API key)."
Write-Host "Dans Cursor : Settings → MCP → Linear → Refresh / Restart si besoin."
Write-Host "Test CLI : python scripts/linear_fieldproof.py whoami"
