# Despliega un commit exacto en el servicio Render mycar-backend sin force-push ni tocar secretos.
# Requiere: $env:RENDER_API_KEY  y  -ServiceId <srv-...>
# No imprime el API key ni secretos del servicio.
param(
    [Parameter(Mandatory = $true)][string]$ServiceId,
    [Parameter(Mandatory = $true)][string]$CommitId,
    [string]$ClearCache = 'do_not_clear'
)
$ErrorActionPreference = 'Stop'
if ([string]::IsNullOrWhiteSpace($env:RENDER_API_KEY)) {
    throw "Define RENDER_API_KEY en el entorno (no lo pegues en Git ni en el chat)."
}
if ($CommitId -notmatch '^[0-9a-f]{40}$') {
    throw "CommitId debe ser SHA completo de 40 hex."
}
$headers = @{
    Authorization = "Bearer $($env:RENDER_API_KEY)"
    Accept        = 'application/json'
    'Content-Type' = 'application/json'
}
# Estado actual (rama / commit) — sin secretos
$svc = Invoke-RestMethod -Method Get -Uri "https://api.render.com/v1/services/$ServiceId" -Headers $headers
$detail = $svc
if ($svc.PSObject.Properties.Name -contains 'service') { $detail = $svc.service }
Write-Host "service=$($detail.name) type=$($detail.type) plan=$($detail.plan)"
Write-Host "repoBranch=$($detail.branch) autoDeploy=$($detail.autoDeploy)"
Write-Host "repo=$($detail.repo)"

# Disparar deploy del commit exacto
$bodyObj = @{
    clearCache = $ClearCache
    commitId   = $CommitId
}
$body = $bodyObj | ConvertTo-Json -Compress
$deploy = Invoke-RestMethod -Method Post -Uri "https://api.render.com/v1/services/$ServiceId/deploys" -Headers $headers -Body $body
$dep = $deploy
if ($deploy.PSObject.Properties.Name -contains 'deploy') { $dep = $deploy.deploy }
Write-Host "deployId=$($dep.id) status=$($dep.status) commit=$($dep.commit.id) message=$($dep.commit.message)"
Write-Host "OK: deploy solicitado. Vigilar hasta live; rollback = redeploy 48c65fadc016736d882fb770648510d0f19d11cf"
