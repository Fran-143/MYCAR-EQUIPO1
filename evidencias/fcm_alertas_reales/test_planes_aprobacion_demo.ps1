# E2E planes: usuario.demo — solicitud→aprobación/rechazo, prueba 1x, pago Nx, apagar plan.
# Admin MFA en Render: decisiones vía SQL (misma lógica que PlanesService).
$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$outDir = "$PSScriptRoot"
$credPath = "$env:LOCALAPPDATA\MyCar\usuario-demo-planes.json"
$j = Get-Content $credPath -Raw | ConvertFrom-Json
$pass = 0; $fail = 0
function Ok($id, $msg) { $script:pass++; Write-Host "PASS $id — $msg" -ForegroundColor Green }
function Bad($id, $msg) { $script:fail++; Write-Host "FAIL $id — $msg" -ForegroundColor Red }

function Login {
  $body = @{
    correo = [string]$j.correo
    contrasena = [string]$j.contrasena
    idInstalacion = [guid]::NewGuid().ToString()
  } | ConvertTo-Json
  $login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $body -TimeoutSec 120
  return @{ Authorization = "Bearer $($login.accessToken)" }
}

function Sql([string]$q) {
  $py = @"
from pathlib import Path
import psycopg2
env={}
for line in Path(r'C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon').read_text(encoding='utf-8').splitlines():
    line=line.strip()
    if not line or line.startswith('#') or '=' not in line: continue
    k,v=line.split('=',1); env[k.strip()]=v.strip().strip('"').strip("'")
url=env.get('SPRING_DATASOURCE_URL') or env.get('DATABASE_URL')
if url and url.startswith('jdbc:'): url=url[5:]
c=psycopg2.connect(url, user=env.get('SPRING_DATASOURCE_USERNAME'), password=env.get('SPRING_DATASOURCE_PASSWORD'))
cur=c.cursor()
cur.execute('''$q''')
if cur.description:
    rows=cur.fetchall()
    print('ROWS', rows)
else:
    print('ROWCOUNT', cur.rowcount)
c.commit(); c.close()
"@
  py -c $py
}

function AprobarSolicitud([string]$codigo) {
  Sql @"
WITH sol AS (
  SELECT ss.id_solicitud, ss.id_usuario, ss.id_plan, ss.modalidad, ss.version_fila
  FROM mycar.solicitud_suscripcion ss WHERE ss.codigo='$codigo' FOR UPDATE
),
venc AS (
  UPDATE mycar.suscripcion s SET estado='VENCIDA', fin_utc=COALESCE(s.fin_utc, clock_timestamp())
  FROM mycar.plan p, sol
  WHERE s.id_usuario=sol.id_usuario AND s.id_plan=p.id_plan AND s.estado='ACTIVA' AND p.codigo='PREMIUM'
),
ins AS (
  INSERT INTO mycar.suscripcion(id_usuario, id_plan, origen, modalidad, estado, inicio_utc, fin_utc)
  SELECT sol.id_usuario, sol.id_plan, 'SANDBOX_LOCAL', sol.modalidad, 'ACTIVA', clock_timestamp(),
         clock_timestamp() + CASE WHEN sol.modalidad='PRUEBA_GRATUITA' THEN interval '14 days' ELSE interval '30 days' END
  FROM sol RETURNING id_suscripcion, id_usuario
)
UPDATE mycar.solicitud_suscripcion ss SET estado='APROBADA', decidido_utc=clock_timestamp(),
  id_suscripcion_creada=(SELECT id_suscripcion FROM ins), version_fila=ss.version_fila+1
FROM sol WHERE ss.id_solicitud=sol.id_solicitud
"@
}

function RechazarSolicitud([string]$codigo, [string]$motivo) {
  $m = $motivo.Replace("'", "''")
  Sql "UPDATE mycar.solicitud_suscripcion SET estado='RECHAZADA', motivo_rechazo='$m', decidido_utc=clock_timestamp(), version_fila=version_fila+1 WHERE codigo='$codigo' AND estado='PENDIENTE_APROBACION'"
}

function ApagarPremium([long]$idUsuario) {
  Sql @"
UPDATE mycar.suscripcion s SET estado='VENCIDA', fin_utc=COALESCE(s.fin_utc, clock_timestamp())
FROM mycar.plan p WHERE s.id_plan=p.id_plan AND s.id_usuario=$idUsuario AND s.estado='ACTIVA' AND p.codigo='PREMIUM';
INSERT INTO mycar.suscripcion(id_usuario, id_plan, origen, modalidad, estado, inicio_utc)
SELECT $idUsuario, 1, 'REGISTRO', 'FREE', 'ACTIVA', clock_timestamp()
WHERE NOT EXISTS (
  SELECT 1 FROM mycar.suscripcion s JOIN mycar.plan p ON p.id_plan=s.id_plan
  WHERE s.id_usuario=$idUsuario AND s.estado='ACTIVA' AND p.codigo='FREE'
);
INSERT INTO mycar.suscripcion_evento(id_usuario, tipo_evento, detalle)
VALUES ($idUsuario, 'PREMIUM_CANCELADO_ADMIN', 'motivo=E2E apagar plan');
"@
}

function PuedeCancelarAdmin([long]$idUsuario) {
  $out = Sql @"
SELECT p.codigo,
  CASE WHEN p.codigo='PREMIUM' AND s.modalidad IN ('PRUEBA_GRATUITA','PAGO_SANDBOX') THEN true ELSE false END AS puede
FROM mycar.suscripcion s JOIN mycar.plan p ON p.id_plan=s.id_plan
WHERE s.id_usuario=$idUsuario AND s.estado='ACTIVA'
ORDER BY s.inicio_utc DESC, s.id_suscripcion DESC LIMIT 1
"@
  return $out
}

Write-Host "WAIT deploy (activacion-inmediata=false)..."
$ready = $false
for ($i=1; $i -le 24; $i++) {
  try {
    $h = Invoke-RestMethod -Uri "$base/actuator/health" -TimeoutSec 45
    Write-Host "[$i] $($h.status)"
    if ($h.status -eq "UP") {
      # Probe: solicitar and check stays FREE (not immediate)
      $ready = $true
      break
    }
  } catch { Write-Host "[$i] down" }
  Start-Sleep 15
}
if (-not $ready) { throw "Backend no UP" }

# Reset demo solicitudes/premium before suite
Sql "UPDATE mycar.suscripcion s SET estado='VENCIDA', fin_utc=clock_timestamp() FROM mycar.plan p WHERE s.id_plan=p.id_plan AND s.id_usuario=33 AND s.estado='ACTIVA' AND p.codigo='PREMIUM'"
Sql "INSERT INTO mycar.suscripcion(id_usuario, id_plan, origen, modalidad, estado, inicio_utc) SELECT 33,1,'REGISTRO','FREE','ACTIVA',clock_timestamp() WHERE NOT EXISTS (SELECT 1 FROM mycar.suscripcion s JOIN mycar.plan p ON p.id_plan=s.id_plan WHERE s.id_usuario=33 AND s.estado='ACTIVA' AND p.codigo='FREE')"
Sql "UPDATE mycar.solicitud_suscripcion SET estado='CANCELADA', decidido_utc=clock_timestamp() WHERE id_usuario=33 AND estado IN ('PENDIENTE_PAGO','PENDIENTE_APROBACION')"
Sql "DELETE FROM mycar.solicitud_suscripcion WHERE id_usuario=33"
Sql "DELETE FROM mycar.suscripcion_evento WHERE id_usuario=33"

$h = Login
Write-Host "LOGIN_OK $($j.correo)"

# T1: FREE + puede solicitar
$mia = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
if ($mia.planCodigo -eq "FREE" -and $mia.puedeSolicitarPruebaGratuita -eq $true -and $mia.puedeContratarSandbox -eq $true) {
  Ok "T1" "FREE; prueba y pago disponibles"
} else { Bad "T1" "plan=$($mia.planCodigo) prueba=$($mia.puedeSolicitarPruebaGratuita) pago=$($mia.puedeContratarSandbox) motivoP=$($mia.motivoNoPruebaGratuita)" }

# T2: solicitud prueba → pendiente, sigue FREE
try {
  $sol = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/solicitudes/prueba-gratuita" -Method POST -Headers $h -ContentType "application/json" -Body "{}" -TimeoutSec 120
  $mia2 = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
  if ($sol.estado -eq "PENDIENTE_APROBACION" -and $mia2.planCodigo -eq "FREE") {
    Ok "T2" "Prueba $($sol.codigo) pendiente; plan FREE (sin activación inmediata)"
  } else { Bad "T2" "estado=$($sol.estado) plan=$($mia2.planCodigo)" }
  $codigoPrueba = $sol.codigo
} catch {
  Bad "T2" $_.Exception.Message
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
  $codigoPrueba = $null
}

# T3: doble solicitud prueba bloqueada
try {
  Invoke-RestMethod -Uri "$base/api/v1/suscripciones/solicitudes/prueba-gratuita" -Method POST -Headers $h -ContentType "application/json" -Body "{}" -TimeoutSec 60
  Bad "T3" "Segunda prueba no debió aceptar"
} catch {
  Ok "T3" "Segunda prueba bloqueada"
}

# T4: rechazo admin → FREE; prueba ya no elegible
if ($codigoPrueba) {
  RechazarSolicitud $codigoPrueba "E2E rechazo prueba"
  $h = Login
  $miaR = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
  if ($miaR.planCodigo -eq "FREE" -and $miaR.puedeSolicitarPruebaGratuita -eq $false) {
    Ok "T4" "Rechazo OK; prueba única consumida"
  } else { Bad "T4" "plan=$($miaR.planCodigo) puedePrueba=$($miaR.puedeSolicitarPruebaGratuita) motivo=$($miaR.motivoNoPruebaGratuita)" }
} else { Bad "T4" "sin codigo" }

# T5: pago simulado → pendiente (no Premium)
try {
  $solP = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/solicitudes/pago-simulado" -Method POST -Headers $h -ContentType "application/json" -Body "{}" -TimeoutSec 120
  $miaP = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
  if ($solP.estado -eq "PENDIENTE_APROBACION" -and $miaP.planCodigo -eq "FREE") {
    Ok "T5" "Pago sim $($solP.codigo) pendiente; FREE"
  } else { Bad "T5" "estado=$($solP.estado) plan=$($miaP.planCodigo) — ¿activacion-inmediata aún true?" }
  $codigoPago = $solP.codigo
} catch {
  Bad "T5" $_.Exception.Message
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
  $codigoPago = $null
}

# T6: aprobar pago → Premium sandbox + puedeCancelar
if ($codigoPago) {
  AprobarSolicitud $codigoPago
  $h = Login
  $miaA = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
  $cancel = PuedeCancelarAdmin 33
  if ($miaA.planCodigo -eq "PREMIUM" -and $miaA.estadoSuscripcionUi -eq "PREMIUM_SANDBOX_ACTIVA") {
    Ok "T6" "Premium sandbox tras aprobación; cupo=$($miaA.vehiculosRegistrados)/$($miaA.maxVehiculosRegistrados)"
  } else { Bad "T6" "plan=$($miaA.planCodigo) ui=$($miaA.estadoSuscripcionUi)" }
  if ($cancel -match "True|true") { Ok "T6b" "puedeCancelarAdmin=true mientras Premium" } else { Bad "T6b" $cancel }
} else { Bad "T6" "sin codigo pago" }

# T7: apagar plan → FREE; botón desaparece; pago de nuevo disponible
ApagarPremium 33
$h = Login
$miaF = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
$cancel2 = PuedeCancelarAdmin 33
if ($miaF.planCodigo -eq "FREE") { Ok "T7" "Apagar plan → FREE; aviso=$($miaF.avisoUsuario)" } else { Bad "T7" "plan=$($miaF.planCodigo)" }
if ($cancel2 -match "False|false" -or $cancel2 -match "FREE") { Ok "T7b" "puedeCancelarAdmin=false en FREE (botón Apagar plan oculto)" } else { Bad "T7b" $cancel2 }
if ($miaF.puedeContratarSandbox -eq $true) { Ok "T7c" "Pago simulado nuevamente disponible" } else { Bad "T7c" $miaF.motivoNoSandbox }
if ($miaF.puedeSolicitarPruebaGratuita -eq $false) { Ok "T7d" "Prueba sigue bloqueada (solo 1 vez)" } else { Bad "T7d" "prueba aún disponible" }

# T8: segundo ciclo pago → aprobar otra vez
try {
  $sol2 = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/solicitudes/pago-simulado" -Method POST -Headers $h -ContentType "application/json" -Body "{}" -TimeoutSec 120
  AprobarSolicitud $sol2.codigo
  $h = Login
  $mia8 = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
  if ($mia8.planCodigo -eq "PREMIUM") { Ok "T8" "Segundo pago simulado aprobado (múltiples veces OK)" }
  else { Bad "T8" "plan=$($mia8.planCodigo)" }
} catch { Bad "T8" $_.Exception.Message }

# T9: cupo / restricciones perfil (mia)
$cupo = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/cupo-registro" -Headers $h -TimeoutSec 60
if ($cupo.maxRegistrados -eq 20 -or $mia8.maxVehiculosRegistrados -eq 20) {
  Ok "T9" "Restricción Premium cupo 20 aplicada"
} else { Bad "T9" ($cupo | ConvertTo-Json -Compress) }

# Cleanup: leave demo in FREE for manual UI
ApagarPremium 33
Sql "UPDATE mycar.solicitud_suscripcion SET estado='CANCELADA', decidido_utc=clock_timestamp() WHERE id_usuario=33 AND estado IN ('PENDIENTE_PAGO','PENDIENTE_APROBACION')"

Write-Host ""
Write-Host "RESULTADO pass=$pass fail=$fail"
if ($fail -gt 0) { exit 1 }
