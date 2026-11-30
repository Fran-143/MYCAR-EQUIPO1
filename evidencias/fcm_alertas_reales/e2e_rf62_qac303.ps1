# RF62 E2E sobre QAC303 (id=15). Conserva QAA101 y QAB202.
$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$outDir = "$PSScriptRoot"
$idVeh = 15
$placa = "QAC303"
$credPath = "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json"
$j = Get-Content $credPath -Raw | ConvertFrom-Json
$loginBody = @{
  correo = [string]$j.correo
  contrasena = [string]$j.contrasena
  idInstalacion = [guid]::NewGuid().ToString()
} | ConvertTo-Json
$login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody -TimeoutSec 120
$h = @{ Authorization = "Bearer $($login.accessToken)" }
Write-Host "LOGIN_OK"

$prefsAntes = Invoke-RestMethod -Uri "$base/api/v1/preferencias-notificacion" -Headers $h -TimeoutSec 60
$rf43GlobalAntes = Invoke-RestMethod -Uri "$base/api/v1/recordatorios-km" -Headers $h -TimeoutSec 60
Write-Host "RF48_ANTES permiso=$($prefsAntes.permisoDispositivo) mant=$($prefsAntes.mantenimiento)"
Write-Host "RF43_GLOBAL_ANTES $($rf43GlobalAntes | ConvertTo-Json -Compress)"

# RF43 frecuencia vehículo
try {
  $cfgBody = @{ frecuencia = "CADA_500_KM" } | ConvertTo-Json
  $cfg = Invoke-RestMethod -Uri "$base/api/v1/recordatorios-km/vehiculos/$idVeh" -Method PUT -Headers $h -ContentType "application/json" -Body $cfgBody -TimeoutSec 60
  Write-Host "RF43_VEH_OK $($cfg | ConvertTo-Json -Compress)"
} catch {
  Write-Host "RF43_VEH_WARN $($_.Exception.Message)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
  # intentar códigos alternativos
  foreach ($f in @("500","CADA_500","INTERDIARIO")) {
    try {
      $cfgBody = @{ frecuencia = $f } | ConvertTo-Json
      $cfg = Invoke-RestMethod -Uri "$base/api/v1/recordatorios-km/vehiculos/$idVeh" -Method PUT -Headers $h -ContentType "application/json" -Body $cfgBody -TimeoutSec 60
      Write-Host "RF43_VEH_OK freq=$f $($cfg | ConvertTo-Json -Compress)"
      break
    } catch { Write-Host "RF43_TRY $f fail" }
  }
}

$prep = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/eliminacion" -Method GET -Headers $h -TimeoutSec 90
$prep | ConvertTo-Json -Depth 8 | Set-Content "$outDir\rf62_prep_15.json" -Encoding utf8
Write-Host "PREP version=$($prep.versionRegistro) deps=$($prep.dependencias | ConvertTo-Json -Compress) principal=$($prep.esPrincipal)"

$elimBody = @{
  idOperacion = [guid]::NewGuid().ToString()
  versionRegistro = $prep.versionRegistro
} | ConvertTo-Json
try {
  $elim = Invoke-RestMethod -Uri "$base/api/v1/vehiculos/$idVeh/eliminacion" -Method POST -Headers $h -ContentType "application/json" -Body $elimBody -TimeoutSec 180
  $elim | ConvertTo-Json -Depth 6 | Set-Content "$outDir\rf62_elim_15.json" -Encoding utf8
  Write-Host "ELIM_OK $($elim | ConvertTo-Json -Compress)"
} catch {
  Write-Host "ELIM_ERR $($_.Exception.Message)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
  throw
}

$prefsDesp = Invoke-RestMethod -Uri "$base/api/v1/preferencias-notificacion" -Headers $h -TimeoutSec 60
$rf43GlobalDesp = Invoke-RestMethod -Uri "$base/api/v1/recordatorios-km" -Headers $h -TimeoutSec 60
Write-Host "RF48_DESP permiso=$($prefsDesp.permisoDispositivo) mant=$($prefsDesp.mantenimiento)"
Write-Host "RF43_GLOBAL_DESP $($rf43GlobalDesp | ConvertTo-Json -Compress)"

$veh = Invoke-RestMethod -Uri "$base/api/v1/vehiculos?filtro=ACTIVO" -Headers $h -TimeoutSec 60
Write-Host "ACTIVOS=$(@($veh.vehiculos).Count)"
@($veh.vehiculos) | ForEach-Object { Write-Host "  $($_.idVehiculo) $($_.placa) principal=$($_.esPrincipal)" }

# Cross-user: otro usuario no aplica aquí; ownership se valida en API.
# Re-registro misma placa
$regBody = @{
  idOperacion = [guid]::NewGuid().ToString()
  marca = "Kia"
  modelo = "Rio"
  usoVehiculoCodigo = "PARTICULAR"
  placa = $placa
  anioFabricacion = 2019
  color = "Gris"
  idTipoMotor = 1
  idCombustible = 1
  kilometrajeInicial = 100
  numeroVin = $null
  numeroSerie = $null
  numeroMotor = $null
  idTipoAceite = 1
  tipoMotorOtro = $null
  combustibleOtro = $null
  tipoAceiteOtro = $null
} | ConvertTo-Json
try {
  $reg = Invoke-RestMethod -Uri "$base/api/v1/vehiculos" -Method POST -Headers $h -ContentType "application/json" -Body $regBody -TimeoutSec 120
  $reg | ConvertTo-Json -Depth 6 | Set-Content "$outDir\rf62_rereg_15.json" -Encoding utf8
  Write-Host "REREG_OK $($reg | ConvertTo-Json -Compress)"
} catch {
  Write-Host "REREG_ERR $($_.Exception.Message)"
  if ($_.ErrorDetails) { Write-Host $_.ErrorDetails.Message }
}

Write-Host "DONE"
