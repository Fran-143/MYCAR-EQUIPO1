# Pruebas API: Free → Premium simulado (cuenta QA). No imprime secretos.
$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$outDir = "$PSScriptRoot"
$credPath = "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json"
$j = Get-Content $credPath -Raw | ConvertFrom-Json

function Login {
  $body = @{
    correo = [string]$j.correo
    contrasena = [string]$j.contrasena
    idInstalacion = [guid]::NewGuid().ToString()
  } | ConvertTo-Json
  $login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $body -TimeoutSec 120
  return @{ Authorization = "Bearer $($login.accessToken)" }
}

Write-Host "WAIT deploy..."
for ($i=1; $i -le 18; $i++) {
  try {
    $h = Invoke-RestMethod -Uri "$base/actuator/health" -TimeoutSec 45
    Write-Host "[$i] $($h.status)"
    if ($h.status -eq "UP") { break }
  } catch { Write-Host "[$i] down" }
  Start-Sleep 15
}

$h = Login
Write-Host "LOGIN_OK"

$cat = Invoke-RestMethod -Uri "$base/api/v1/planes" -Headers $h -TimeoutSec 90
$cat | ConvertTo-Json -Depth 6 | Set-Content "$outDir\planes_catalogo.json" -Encoding utf8
Write-Host "CATALOG sandbox=$($cat.sandboxLocalDisponible) prueba=$($cat.pruebaGratuitaHabilitada) preferido=$($cat.proveedorPreferido)"
@($cat.planes) | ForEach-Object {
  Write-Host "  $($_.codigo) listo=$($_.listoParaContratar) sandboxFlag=$($_.contratacionSandboxHabilitada) precio=$($_.moneda) $($_.precioDemo) motivo=$($_.motivoNoContratable)"
}

$mia1 = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
$mia1 | ConvertTo-Json -Depth 6 | Set-Content "$outDir\planes_mia_antes.json" -Encoding utf8
Write-Host "MIA_ANTES plan=$($mia1.planCodigo) estado=$($mia1.estado) puedeSandbox=$($mia1.puedeContratarSandbox) cupo=$($mia1.vehiculosRegistrados)/$($mia1.maxVehiculosRegistrados) motivo=$($mia1.motivoNoSandbox)"

# Cancelar no aplica: no confirmamos aún.
# Doble POST: primero OK, segundo debe fallar con SOLICITUD_ABIERTA o YA_PREMIUM
try {
  $sol = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/solicitudes/pago-simulado" -Method POST -Headers $h -ContentType "application/json" -Body "{}" -TimeoutSec 120
  $sol | ConvertTo-Json -Depth 6 | Set-Content "$outDir\planes_pago_sim.json" -Encoding utf8
  Write-Host "PAGO_SIM codigo=$($sol.codigo) estado=$($sol.estado) modalidad=$($sol.modalidad)"
} catch {
  Write-Host "PAGO_SIM_ERR $($_.Exception.Message)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
}

$mia2 = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h -TimeoutSec 90
$mia2 | ConvertTo-Json -Depth 6 | Set-Content "$outDir\planes_mia_despues.json" -Encoding utf8
Write-Host "MIA_DESP plan=$($mia2.planCodigo) estado=$($mia2.estado) modalidad=$($mia2.modalidad) ui=$($mia2.estadoSuscripcionUi) fin=$($mia2.finUtc) cupo=$($mia2.vehiculosRegistrados)/$($mia2.maxVehiculosRegistrados)"

Write-Host "DUPLICATE..."
try {
  Invoke-RestMethod -Uri "$base/api/v1/suscripciones/solicitudes/pago-simulado" -Method POST -Headers $h -ContentType "application/json" -Body "{}" -TimeoutSec 90
  Write-Host "DUP_UNEXPECTED_OK"
} catch {
  Write-Host "DUP_STATUS $($_.Exception.Response.StatusCode.value__)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
}

$cupo = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/cupo-registro" -Headers $h -TimeoutSec 60
Write-Host "CUPO $($cupo | ConvertTo-Json -Compress)"

# Relogin persistencia
$h2 = Login
$mia3 = Invoke-RestMethod -Uri "$base/api/v1/suscripciones/mia" -Headers $h2 -TimeoutSec 90
Write-Host "RELOGIN plan=$($mia3.planCodigo) estado=$($mia3.estado) modalidad=$($mia3.modalidad)"

Write-Host "DONE"
