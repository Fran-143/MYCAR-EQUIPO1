# Encola+despacha push contra Neon (simular-envio) para evidenciar outbox.
# No imprime secretos. Puerto 18082.
$ErrorActionPreference = "Stop"
$raiz = "C:\Proyectos\MyCarEquipo1-talleres-apk"
Get-Content "$raiz\.env.neon" | ForEach-Object {
  if ($_ -match '^\s*#' -or $_ -notmatch '=') { return }
  $k,$v = $_.Split('=',2)
  Set-Item -Path ("Env:"+$k.Trim()) -Value $v.Trim()
}
$env:MYCAR_CRON_SECRET = "local-push-diag-" + [guid]::NewGuid().ToString("N").Substring(0,12)
$env:SPRING_PROFILES_ACTIVE = "neon"
$cron = $env:MYCAR_CRON_SECRET
Set-Location "$raiz\backend"
$log = "$raiz\evidencias\fcm_alertas_reales\push_local_neon.log"
if (Test-Path $log) { Remove-Item $log -Force }
$p = Start-Process -FilePath ".\mvnw.cmd" -ArgumentList @(
  "-q","-DskipTests","spring-boot:run",
  "-Dspring-boot.run.arguments=--server.port=18082 --mycar.fcm.habilitado=false --mycar.fcm.simular-envio=true --mycar.fcm.forzar-ventana=true --mycar.fcm.worker-habilitado=false --spring.flyway.enabled=false --mycar.cron.secret=$cron"
) -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err" -WindowStyle Hidden
Write-Host "PID=$($p.Id) waiting health..."
$up=$false
for ($i=1; $i -le 60; $i++) {
  try {
    $h = Invoke-WebRequest "http://127.0.0.1:18082/actuator/health" -UseBasicParsing -TimeoutSec 3
    if ($h.StatusCode -eq 200) { $up=$true; break }
  } catch {}
  Start-Sleep -Seconds 5
}
if (-not $up) {
  Write-Host "FAIL boot"
  Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
  exit 1
}
Write-Host "POST despachar..."
$r = Invoke-WebRequest -Method POST "http://127.0.0.1:18082/api/v1/interno/push/despachar-recordatorios" `
  -Headers @{ "X-MyCar-Cron-Secret" = $cron } -UseBasicParsing -TimeoutSec 120
Write-Host "status=$($r.StatusCode) body=$($r.Content)"
Set-Content "$raiz\evidencias\fcm_alertas_reales\push_local_despacho.json" -Value $r.Content -Encoding utf8
Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
Write-Host "stopped"
