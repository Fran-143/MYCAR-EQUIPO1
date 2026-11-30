# Ensayo RF23 COMPLETO en Postgres Docker local (US$0). NO toca Neon produccion.
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
$report = Join-Path $env:TEMP "mycar_rf23_ensayo_local.txt"
Remove-Item $report -Force -ErrorAction SilentlyContinue
function Log([string]$s) { Add-Content -LiteralPath $report -Value $s; Write-Host $s }

$pgName = "mycar-rf23-ensayo"
$pgPort = 55432
$pgPass = "rf23_ensayo_local_only"
$cronSecret = "rf23-ensayo-cron-secret-local"
$jwtSecret = [Convert]::ToBase64String((1..48 | ForEach-Object { Get-Random -Maximum 256 }) -as [byte[]])
$baseUrl = "http://127.0.0.1:18080"
$jdbc = "jdbc:postgresql://127.0.0.1:${pgPort}/mycar_rf23_ensayo"

Log "=== RF23 ensayo local COMPLETO $(Get-Date -Format o) ==="

cmd /c "docker rm -f $pgName >nul 2>&1"
$run = cmd /c "docker run -d --name $pgName -e POSTGRES_USER=mycar -e POSTGRES_PASSWORD=$pgPass -e POSTGRES_DB=mycar_rf23_ensayo -p ${pgPort}:5432 postgres:16-alpine"
if (-not $run) { throw "docker run fallo" }
Log "postgres=$pgName"

$ready = $false
for ($i = 0; $i -lt 90; $i++) {
  cmd /c "docker exec $pgName pg_isready -U mycar -d mycar_rf23_ensayo >nul 2>&1"
  if ($LASTEXITCODE -eq 0) {
    # Confirm SQL session works (pg_isready can race with accept)
    $probe = docker exec $pgName psql -U mycar -d mycar_rf23_ensayo -tAc "SELECT 1"
    if (($probe | Out-String).Trim() -eq "1") { $ready = $true; break }
  }
  Start-Sleep -Seconds 1
}
if (-not $ready) { throw "Postgres no listo" }
Log "postgres_ready"
Start-Sleep -Seconds 2

# Migraciones MVP por orden (sin Flyway Maven)
$migDir = Join-Path $raiz "backend\src\main\resources\db\mvp"
Get-ChildItem $migDir -Filter "V*.sql" | Sort-Object {
  if ($_.Name -match '^V(\d+)__') { [int]$Matches[1] } else { 9999 }
} | ForEach-Object {
  Log "migrate $($_.Name)"
  Get-Content -LiteralPath $_.FullName -Raw | docker exec -i $pgName psql -U mycar -d mycar_rf23_ensayo -v ON_ERROR_STOP=1 | Out-Null
  if ($LASTEXITCODE -ne 0) { throw "Fallo $($_.Name)" }
}
Log "migrations_ok"

$seed = @'
SET search_path TO mycar, public;
SELECT set_config('timezone','UTC', false);

INSERT INTO mycar.usuario(correo,password_hash,nombre,apellido,fecha_nacimiento,consentimiento_privacidad_fecha_utc,consentimiento_privacidad_version,estado_cuenta)
VALUES ('a-ensayo@example.invalid', repeat('x',60), 'Ana', 'Ensayo', DATE '1990-01-15', clock_timestamp(), '1.0', 'ACTIVA');
INSERT INTO mycar.preferencia_notificacion(id_usuario, mantenimiento_on, permiso_dispositivo)
SELECT id_usuario, TRUE, 'CONCEDIDO' FROM mycar.usuario WHERE correo='a-ensayo@example.invalid';
INSERT INTO mycar.dispositivo_push(id_usuario, id_instalacion, proveedor, token, activo)
SELECT id_usuario, '11111111-1111-4111-8111-111111111111', 'FCM', 'token-ensayo-a-fake-not-real', TRUE
FROM mycar.usuario WHERE correo='a-ensayo@example.invalid';
INSERT INTO mycar.vehiculo(id_usuario,placa,marca,modelo,uso_vehiculo_codigo,anio_fabricacion,color,id_tipo_motor,id_combustible)
SELECT u.id_usuario,'ABC123','Marca','Modelo','PARTICULAR',2020,'Azul',
  (SELECT id_tipo_motor FROM mycar.tipo_motor WHERE codigo='COMBUSTION'),
  (SELECT id_combustible FROM mycar.combustible WHERE codigo='GASOLINA')
FROM mycar.usuario u WHERE u.correo='a-ensayo@example.invalid';
INSERT INTO mycar.operacion_idempotente(id_operacion,id_usuario,tipo_operacion,hash_solicitud)
SELECT 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', id_usuario, 'REGISTRAR_VEHICULO', repeat('1',64)
FROM mycar.usuario WHERE correo='a-ensayo@example.invalid';
INSERT INTO mycar.lectura_kilometraje(id_vehiculo, valor_km, origen, id_operacion, fecha_lectura_utc)
SELECT v.id_vehiculo, 10000, 'INICIAL', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', clock_timestamp()
FROM mycar.vehiculo v JOIN mycar.usuario u ON u.id_usuario=v.id_usuario WHERE u.correo='a-ensayo@example.invalid';
UPDATE mycar.operacion_idempotente SET estado='CONFIRMADA',
  respuesta_json=jsonb_build_object('idVehiculo', (SELECT id_vehiculo FROM mycar.vehiculo v JOIN mycar.usuario u ON u.id_usuario=v.id_usuario WHERE u.correo='a-ensayo@example.invalid'))
WHERE id_operacion='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';

-- Usuario B DENEGADO (+ lectura) antes de alertas historicas
INSERT INTO mycar.usuario(correo,password_hash,nombre,apellido,fecha_nacimiento,consentimiento_privacidad_fecha_utc,consentimiento_privacidad_version,estado_cuenta)
VALUES ('b-ensayo@example.invalid', repeat('x',60), 'Beto', 'Ensayo', DATE '1991-02-20', clock_timestamp(), '1.0', 'ACTIVA');
INSERT INTO mycar.preferencia_notificacion(id_usuario, mantenimiento_on, permiso_dispositivo)
SELECT id_usuario, TRUE, 'DENEGADO' FROM mycar.usuario WHERE correo='b-ensayo@example.invalid';
INSERT INTO mycar.vehiculo(id_usuario,placa,marca,modelo,uso_vehiculo_codigo,anio_fabricacion,color,id_tipo_motor,id_combustible)
SELECT u.id_usuario,'XYZ987','Marca','Modelo','PARTICULAR',2019,'Rojo',
  (SELECT id_tipo_motor FROM mycar.tipo_motor WHERE codigo='COMBUSTION'),
  (SELECT id_combustible FROM mycar.combustible WHERE codigo='GASOLINA')
FROM mycar.usuario u WHERE u.correo='b-ensayo@example.invalid';
INSERT INTO mycar.operacion_idempotente(id_operacion,id_usuario,tipo_operacion,hash_solicitud)
SELECT 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', id_usuario, 'REGISTRAR_VEHICULO', repeat('2',64)
FROM mycar.usuario WHERE correo='b-ensayo@example.invalid';
INSERT INTO mycar.lectura_kilometraje(id_vehiculo, valor_km, origen, id_operacion, fecha_lectura_utc)
SELECT v.id_vehiculo, 5000, 'INICIAL', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', clock_timestamp()
FROM mycar.vehiculo v JOIN mycar.usuario u ON u.id_usuario=v.id_usuario WHERE u.correo='b-ensayo@example.invalid';
UPDATE mycar.operacion_idempotente SET estado='CONFIRMADA',
  respuesta_json=jsonb_build_object('idVehiculo', (SELECT id_vehiculo FROM mycar.vehiculo v JOIN mycar.usuario u ON u.id_usuario=v.id_usuario WHERE u.correo='b-ensayo@example.invalid'))
WHERE id_operacion='bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';

-- Alertas controladas: triggers OFF (mismo patron que tests MVP desechables)
BEGIN;
SET LOCAL session_replication_role = replica;

-- A1 PROGRAMADA -> debe pasar a PENDIENTE (objetivo = hoy)
INSERT INTO mycar.alerta(id_vehiculo,id_tipo_mantenimiento,criterio,origen_calculo,unidad_tiempo,cantidad_tiempo,fecha_base,fecha_objetivo,estado,firma_equivalencia,creada_utc)
SELECT v.id_vehiculo, tm.id_tipo_mantenimiento, 'POR_TIEMPO', 'DESDE_HOY', 'SEMANAS', 1,
       ((now() AT TIME ZONE 'America/Lima')::date - 7),
       (now() AT TIME ZONE 'America/Lima')::date,
       'PROGRAMADA', repeat('a',64),
       (((now() AT TIME ZONE 'America/Lima')::date - 7)::timestamp AT TIME ZONE 'America/Lima')
FROM mycar.vehiculo v
JOIN mycar.usuario u ON u.id_usuario=v.id_usuario
JOIN mycar.tipo_mantenimiento tm ON tm.codigo='MANTENIMIENTO_GENERAL'
WHERE u.correo='a-ensayo@example.invalid';

-- A2 VENCIDA estable + notif previa (upsert idempotente)
INSERT INTO mycar.alerta(id_vehiculo,id_tipo_mantenimiento,criterio,origen_calculo,unidad_tiempo,cantidad_tiempo,fecha_base,fecha_objetivo,estado,firma_equivalencia,creada_utc,fecha_vencida_verificable)
SELECT v.id_vehiculo, tm.id_tipo_mantenimiento, 'POR_TIEMPO', 'DESDE_HOY', 'SEMANAS', 8,
       ((now() AT TIME ZONE 'America/Lima')::date - 86),
       ((now() AT TIME ZONE 'America/Lima')::date - 30),
       'VENCIDA', repeat('b',64),
       (((now() AT TIME ZONE 'America/Lima')::date - 86)::timestamp AT TIME ZONE 'America/Lima'),
       ((now() AT TIME ZONE 'America/Lima')::date - 15)
FROM mycar.vehiculo v
JOIN mycar.usuario u ON u.id_usuario=v.id_usuario
JOIN mycar.tipo_mantenimiento tm ON tm.codigo='CAMBIO_ACEITE'
WHERE u.correo='a-ensayo@example.invalid';

INSERT INTO mycar.notificacion(id_usuario,categoria,id_alerta,id_vehiculo,estado_gestion,leida,titulo,cuerpo,destino)
SELECT u.id_usuario,'MANTENIMIENTO',a.id_alerta,v.id_vehiculo,'PENDIENTE',FALSE,'prev','prev','DETALLE_ALERTA'
FROM mycar.usuario u
JOIN mycar.vehiculo v ON v.id_usuario=u.id_usuario
JOIN mycar.alerta a ON a.id_vehiculo=v.id_vehiculo AND a.firma_equivalencia=repeat('b',64)
WHERE u.correo='a-ensayo@example.invalid';

-- B1 PROGRAMADA -> VENCIDA (objetivo hace 20 dias)
INSERT INTO mycar.alerta(id_vehiculo,id_tipo_mantenimiento,criterio,origen_calculo,unidad_tiempo,cantidad_tiempo,fecha_base,fecha_objetivo,estado,firma_equivalencia,creada_utc)
SELECT v.id_vehiculo, tm.id_tipo_mantenimiento, 'POR_TIEMPO', 'DESDE_HOY', 'SEMANAS', 8,
       ((now() AT TIME ZONE 'America/Lima')::date - 76),
       ((now() AT TIME ZONE 'America/Lima')::date - 20),
       'PROGRAMADA', repeat('c',64),
       (((now() AT TIME ZONE 'America/Lima')::date - 76)::timestamp AT TIME ZONE 'America/Lima')
FROM mycar.vehiculo v
JOIN mycar.usuario u ON u.id_usuario=v.id_usuario
JOIN mycar.tipo_mantenimiento tm ON tm.codigo='MANTENIMIENTO_GENERAL'
WHERE u.correo='b-ensayo@example.invalid';

INSERT INTO mycar.historial_alerta(id_alerta,estado_nuevo,motivo,version_destino)
SELECT id_alerta, estado, 'INICIAL_RF22', 0 FROM mycar.alerta;

COMMIT;

SELECT 'seed' AS t, (SELECT COUNT(*) FROM mycar.alerta) AS alertas, (SELECT COUNT(*) FROM mycar.notificacion) AS notif;
'@

$seed | docker exec -i $pgName psql -U mycar -d mycar_rf23_ensayo -v ON_ERROR_STOP=1
if ($LASTEXITCODE -ne 0) { throw "Seed fallo" }
Log "seed_ok"

$before = docker exec $pgName psql -U mycar -d mycar_rf23_ensayo -tAc "SELECT estado||'='||COUNT(*) FROM mycar.alerta GROUP BY estado ORDER BY 1; SELECT 'notif='||COUNT(*) FROM mycar.notificacion; SELECT 'outbox='||COUNT(*) FROM mycar.outbox_push;"
Log "BEFORE:`n$before"

$logOut = Join-Path $env:TEMP "mycar_rf23_backend_ensayo.out.log"
$logErr = Join-Path $env:TEMP "mycar_rf23_backend_ensayo.err.log"
Remove-Item $logOut,$logErr -Force -ErrorAction SilentlyContinue
$backendDir = Join-Path $raiz "backend"
$argLine = "-q -Dmaven.test.skip=true spring-boot:run `"-Dspring-boot.run.arguments=--server.port=18080 --mycar.rf23.evaluacion-diaria-habilitada=false --mycar.fcm.habilitado=false --mycar.fcm.worker-habilitado=false --mycar.verificacion.mail.modo=desarrollo --mycar.cron.secret=$cronSecret --spring.flyway.enabled=false --spring.datasource.url=$jdbc --spring.datasource.username=mycar --spring.datasource.password=$pgPass --mycar.auth.jwt-secret-base64=$jwtSecret --mycar.auth.access-ttl=PT2H --mycar.auth.session-ttl=P1D --spring.mail.host=127.0.0.1 --spring.mail.port=1025`""
$proc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c","cd /d `"$backendDir`" && mvn.cmd $argLine" -PassThru -RedirectStandardOutput $logOut -RedirectStandardError $logErr -WindowStyle Hidden
Log "backend_pid=$($proc.Id)"

$up = $false
for ($i = 0; $i -lt 120; $i++) {
  try {
    $h = Invoke-RestMethod "$baseUrl/actuator/health" -TimeoutSec 2
    if ($h.status -eq "UP") { $up = $true; break }
  } catch {}
  if ($proc.HasExited) { break }
  Start-Sleep -Seconds 2
}
if (-not $up) {
  Log "backend_log_tail:"
  Get-Content $logOut,$logErr -Tail 80 -ErrorAction SilentlyContinue | ForEach-Object { Log $_ }
  throw "Backend no arranco"
}
Log "backend_UP"

try {
  Invoke-WebRequest "$baseUrl/api/v1/interno/alertas/evaluar-programadas" -Method POST -ContentType "application/json" -Body '{"modo":"COMPLETO"}' -UseBasicParsing -TimeoutSec 20 | Out-Null
  Log "auth_noauth=UNEXPECTED"
} catch {
  $c = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
  Log "auth_noauth=$c"
}

function Invoke-Completo {
  Invoke-RestMethod -Uri "$baseUrl/api/v1/interno/alertas/evaluar-programadas" -Method POST `
    -Headers @{ "X-MyCar-Cron-Secret" = $cronSecret } `
    -ContentType "application/json" -Body '{"modo":"COMPLETO"}' -TimeoutSec 60
}

$r1 = Invoke-Completo
Log ("COMPLETO_1 ok={0} modo={1} veh={2} cambios={3} omitido={4} err={5}" -f $r1.ok,$r1.modo,$r1.vehiculos,$r1.cambiosEstado,$r1.omitidoEnCurso,$r1.erroresVehiculo)

$after1 = docker exec $pgName psql -U mycar -d mycar_rf23_ensayo -tAc @"
SELECT 'estados='||string_agg(estado||':'||c, ',' ORDER BY estado) FROM (SELECT estado, COUNT(*)::text c FROM mycar.alerta GROUP BY estado) s;
SELECT 'notif='||COUNT(*) FROM mycar.notificacion;
SELECT 'hist_rf23='||COUNT(*) FROM mycar.historial_alerta WHERE motivo='SINCRONIZACION_RF23';
SELECT 'outbox='||COUNT(*) FROM mycar.outbox_push;
SELECT 'outbox_a='||COUNT(*) FROM mycar.outbox_push o JOIN mycar.usuario u ON u.id_usuario=o.id_usuario WHERE u.correo='a-ensayo@example.invalid';
SELECT 'outbox_b='||COUNT(*) FROM mycar.outbox_push o JOIN mycar.usuario u ON u.id_usuario=o.id_usuario WHERE u.correo='b-ensayo@example.invalid';
SELECT 'trans='||COALESCE(string_agg(estado_anterior||'>'||estado_nuevo, ',' ORDER BY id_historial_alerta),'')
FROM mycar.historial_alerta WHERE motivo='SINCRONIZACION_RF23';
"@
Log "AFTER_1:`n$after1"

$r2 = Invoke-Completo
Log ("COMPLETO_2 ok={0} modo={1} veh={2} cambios={3} omitido={4} err={5}" -f $r2.ok,$r2.modo,$r2.vehiculos,$r2.cambiosEstado,$r2.omitidoEnCurso,$r2.erroresVehiculo)

$after2 = docker exec $pgName psql -U mycar -d mycar_rf23_ensayo -tAc @"
SELECT 'notif='||COUNT(*) FROM mycar.notificacion;
SELECT 'hist_rf23='||COUNT(*) FROM mycar.historial_alerta WHERE motivo='SINCRONIZACION_RF23';
SELECT 'outbox='||COUNT(*) FROM mycar.outbox_push;
"@
Log "AFTER_2:`n$after2"

$pass = $true
function Expect([bool]$cond, [string]$msg) {
  if ($cond) { Log "PASS $msg" } else { Log "FAIL $msg"; $script:pass = $false }
}

Expect ($r1.cambiosEstado -ge 2) "cambios_run1>=2 got=$($r1.cambiosEstado)"
Expect ($r2.cambiosEstado -eq 0) "idempotencia_cambios_run2=0 got=$($r2.cambiosEstado)"
$h1 = ([regex]::Match(($after1 -join "`n"), 'hist_rf23=(\d+)')).Groups[1].Value
$h2 = ([regex]::Match(($after2 -join "`n"), 'hist_rf23=(\d+)')).Groups[1].Value
Expect ($h1 -eq $h2 -and $h1 -ne "") "idempotencia_hist $h1==$h2"
$oa = ([regex]::Match(($after1 -join "`n"), 'outbox_a=(\d+)')).Groups[1].Value
$ob = ([regex]::Match(($after1 -join "`n"), 'outbox_b=(\d+)')).Groups[1].Value
Expect ([int]$oa -ge 1) "RF48_outbox_a>=1 got=$oa"
Expect ([int]$ob -eq 0) "RF48_outbox_b=0 got=$ob"
$n2 = ([regex]::Match(($after2 -join "`n"), 'notif=(\d+)')).Groups[1].Value
Expect ([int]$n2 -ge 2) "notif>=2 got=$n2"
$o1 = ([regex]::Match(($after1 -join "`n"), '(?m)^outbox=(\d+)')).Groups[1].Value
$o2 = ([regex]::Match(($after2 -join "`n"), '(?m)^outbox=(\d+)')).Groups[1].Value
Expect ($o1 -eq $o2) "idempotencia_outbox $o1==$o2"

try {
  $w = Invoke-RestMethod "https://mycar-alertas-cron.mycargrupo1.workers.dev/" -TimeoutSec 30
  Expect ($w.evalModoVars -eq "SIMULAR") "worker_prod_SIMULAR"
  Expect (@($w.cronTriggers).Count -eq 0) "worker_prod_crons_empty"
  Expect ($w.runManualFuerza -eq "SIMULAR") "worker_prod_run_SIMULAR"
} catch { Log "WARN worker $($_.Exception.Message)" }

try { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue } catch {}
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
  Where-Object { $_.Name -eq 'java.exe' -and $_.CommandLine -match '18080' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
cmd /c "docker rm -f $pgName >nul 2>&1"
Log "cleanup_done"
if ($pass) { Log "RESULTADO=PASS"; exit 0 } else { Log "RESULTADO=FAIL"; exit 1 }
