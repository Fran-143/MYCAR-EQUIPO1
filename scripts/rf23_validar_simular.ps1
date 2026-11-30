# Validación SIMULAR (RF23 cron). Ejecutar en PowerShell interactivo.
# No imprime el secreto. Escribe informe en %TEMP%\mycar_rf23_validacion.txt
$ErrorActionPreference = "Stop"
$report = Join-Path $env:TEMP "mycar_rf23_validacion.txt"
function Out([string]$s) { Add-Content -LiteralPath $report -Value $s; Write-Host $s }

Remove-Item -LiteralPath $report -Force -ErrorAction SilentlyContinue
Out "=== MyCar RF23 SIMULAR validation $(Get-Date -Format o) ==="

$sec = Read-Host -AsSecureString "MYCAR_CRON_SECRET / CRON_SECRET"
$bstr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
$secret = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($bstr)
[Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
if ([string]::IsNullOrWhiteSpace($secret)) { throw "Secreto vacio" }

$base = "https://mycar-backend-1dxi.onrender.com"
$worker = "https://mycar-alertas-cron.mycargrupo1.workers.dev"
$hdr = @{ "X-MyCar-Cron-Secret" = $secret }
$raiz = Split-Path -Parent $PSScriptRoot
Get-Content -LiteralPath (Join-Path $raiz ".env.neon") | ForEach-Object {
    if ($_ -match '^\s*#' -or $_ -notmatch '=') { return }
    $k, $v = $_.Split('=', 2)
    Set-Item -Path ("Env:" + $k.Trim()) -Value $v.Trim()
}
$url = $env:SPRING_DATASOURCE_URL
if ($url -notmatch 'jdbc:postgresql://([^/:?]+)(?::(\d+))?/([^?]+)') { throw "URL JDBC" }
$hostPg = $Matches[1]; $portPg = if ($Matches[2]) { $Matches[2] } else { "5432" }; $dbPg = $Matches[3]
$userPg = $env:SPRING_DATASOURCE_USERNAME
$env:PGPASSWORD = $env:SPRING_DATASOURCE_PASSWORD
$env:PGSSLMODE = "require"

$q = @"
SELECT 'alerta' t, COUNT(*)::text c FROM mycar.alerta
UNION ALL SELECT 'historial_alerta', COUNT(*)::text FROM mycar.historial_alerta
UNION ALL SELECT 'notificacion', COUNT(*)::text FROM mycar.notificacion
UNION ALL SELECT 'outbox_push', COUNT(*)::text FROM mycar.outbox_push
UNION ALL SELECT 'outbox_pendiente', COUNT(*)::text FROM mycar.outbox_push WHERE estado IN ('PENDIENTE','ENVIANDO')
UNION ALL SELECT 'dispositivo_activo', COUNT(*)::text FROM mycar.dispositivo_push WHERE activo
UNION ALL SELECT 'max_alerta', COALESCE(MAX(id_alerta),0)::text FROM mycar.alerta
UNION ALL SELECT 'max_hist', COALESCE(MAX(id_historial_alerta),0)::text FROM mycar.historial_alerta
UNION ALL SELECT 'max_notif', COALESCE(MAX(id_notificacion),0)::text FROM mycar.notificacion
UNION ALL SELECT 'max_outbox', COALESCE(MAX(id_outbox),0)::text FROM mycar.outbox_push;
"@

function NeonSnap {
    ($q | docker run --rm -i -e PGPASSWORD -e PGSSLMODE postgres:16-alpine `
        psql -h $hostPg -p $portPg -U $userPg -d $dbPg -tAc) -join "`n"
}

Out "--- worker GET / ---"
try {
    $w = Invoke-RestMethod -Uri "$worker/" -TimeoutSec 30
    Out ("worker service={0} evalModoVars={1} cronTriggers={2} runManualFuerza={3}" -f `
        $w.service, $w.evalModoVars, ($w.cronTriggers -join ','), $w.runManualFuerza)
} catch { Out "worker_GET_FAIL $($_.Exception.Message)" }

Out "--- auth negative ---"
foreach ($label in @("noauth","badsecret")) {
    try {
        $headers = @{}
        if ($label -eq "badsecret") { $headers["X-MyCar-Cron-Secret"] = "wrong" }
        Invoke-WebRequest -Uri "$base/api/v1/interno/alertas/evaluar-programadas" -Method POST `
            -Headers $headers -ContentType "application/json" -Body '{"modo":"SIMULAR"}' `
            -UseBasicParsing -TimeoutSec 60 | Out-Null
        Out "$label=UNEXPECTED_OK"
    } catch {
        $code = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
        Out "$label=$code"
    }
}

Out "--- neon baseline ---"
$before = NeonSnap
Out $before

$sw = [Diagnostics.Stopwatch]::StartNew()
try {
    $h = Invoke-RestMethod "$base/actuator/health" -TimeoutSec 120
    Out ("health={0} ms={1}" -f $h.status, $sw.ElapsedMilliseconds)
} catch { Out ("health_FAIL ms={0}" -f $sw.ElapsedMilliseconds) }

$sw.Restart()
try {
    $r = Invoke-RestMethod -Uri "$base/api/v1/interno/alertas/evaluar-programadas" -Method POST `
        -Headers $hdr -ContentType "application/json" -Body '{"modo":"SIMULAR"}' -TimeoutSec 120
    Out ("backend_simular ok={0} modo={1} vehiculos={2} cambios={3} omitido={4} ms={5}" -f `
        $r.ok, $r.modo, $r.vehiculos, $r.cambiosEstado, $r.omitidoEnCurso, $sw.ElapsedMilliseconds)
} catch {
    $code = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
    Out "backend_simular_FAIL http=$code ms=$($sw.ElapsedMilliseconds)"
}

$jobs = 1..2 | ForEach-Object {
    Start-Job -ScriptBlock {
        param($b, $s)
        try {
            Invoke-RestMethod -Uri "$b/api/v1/interno/alertas/evaluar-programadas" -Method POST `
                -Headers @{ "X-MyCar-Cron-Secret" = $s } -ContentType "application/json" `
                -Body '{"modo":"SIMULAR"}' -TimeoutSec 120
        } catch { [pscustomobject]@{ error = $_.Exception.Message } }
    } -ArgumentList $base, $secret
}
$i = 0
foreach ($j in $jobs) {
    $x = Receive-Job $j -Wait; Remove-Job $j -Force; $i++
    if ($x.error) { Out "concurrent_$i ERROR=$($x.error)" }
    else { Out ("concurrent_$i omitido={0} veh={1} modo={2}" -f $x.omitidoEnCurso, $x.vehiculos, $x.modo) }
}

$sw.Restart()
try {
    $wr = Invoke-RestMethod -Uri "$worker/run" -Method POST -Headers $hdr -TimeoutSec 180
    Out ("worker_run ok={0} modo={1} reason={2} status={3} ms={4}" -f `
        $wr.ok, $wr.modo, $wr.reason, $wr.status, $sw.ElapsedMilliseconds)
    if ($wr.body) { Out ("worker_body={0}" -f $wr.body.Substring(0, [Math]::Min(240, $wr.body.Length))) }
} catch {
    $code = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
    Out "worker_run_FAIL http=$code ms=$($sw.ElapsedMilliseconds)"
}

try {
    Invoke-WebRequest -Uri "$worker/run" -Method POST -UseBasicParsing -TimeoutSec 30 | Out-Null
    Out "worker_run_noauth=UNEXPECTED"
} catch {
    $code = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
    Out "worker_run_noauth=$code"
}

Out "--- neon after ---"
$after = NeonSnap
Out $after
Out ("NEON_IDENTICAL={0}" -f ($before -eq $after))

$secret = $null; $hdr = $null; $sec = $null
Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
Out "DONE report=$report"
Write-Host "`nInforme: $report" -ForegroundColor Green
