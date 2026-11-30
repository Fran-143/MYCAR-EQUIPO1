# Cierre 1.0.4: login QA, probe Render, push KM, RF62 disposable. No imprime secretos.
$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$outDir = "$PSScriptRoot"
$credPath = "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json"
$j = Get-Content $credPath -Raw | ConvertFrom-Json
$loginBody = @{
  correo = [string]$j.correo
  contrasena = [string]$j.contrasena
  idInstalacion = [guid]::NewGuid().ToString()
} | ConvertTo-Json
Write-Host "LOGIN..."
$login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody -TimeoutSec 120
$token = [string]$login.accessToken
if (-not $token) { throw "Sin accessToken" }
$h = @{ Authorization = "Bearer $token" }
Write-Host "LOGIN_OK"

# Probe: listado vehículos
$veh = Invoke-RestMethod -Uri "$base/api/v1/vehiculos?filtro=ACTIVO" -Headers $h -TimeoutSec 60
$veh | ConvertTo-Json -Depth 6 | Set-Content "$outDir\cierre_vehiculos.json" -Encoding utf8
Write-Host ("VEHICULOS_ACTIVOS=" + @($veh.vehiculos).Count)

# Preferencias RF48
try {
  $prefs = Invoke-RestMethod -Uri "$base/api/v1/preferencias-notificacion" -Headers $h -TimeoutSec 60
  $prefs | ConvertTo-Json -Depth 5 | Set-Content "$outDir\cierre_rf48.json" -Encoding utf8
  Write-Host ("RF48 permiso=" + $prefs.permisoDispositivo + " mant=" + $prefs.mantenimiento)
} catch {
  Write-Host ("RF48_ERR=" + $_.Exception.Message)
}

# Alertas vehículo 13 (QA known)
$idVeh = 13
$alertas = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas" -Headers $h -TimeoutSec 90
$alertas | ConvertTo-Json -Depth 8 | Set-Content "$outDir\cierre_alertas_13.json" -Encoding utf8
Write-Host ("ALERTAS_13=" + @($alertas.alertas).Count + " cambios=" + $alertas.cambiosEstado)

# Contexto km / mantenimiento
$ctx = Invoke-RestMethod -Uri "$base/api/v1/rf17/contexto" -Headers $h -TimeoutSec 60
$ctxVeh = @($ctx.vehiculos) | Where-Object { $_.idVehiculo -eq $idVeh } | Select-Object -First 1
Write-Host ("KM_ACTUAL_13=" + $ctxVeh.kmActual + " fecha=" + $ctxVeh.fechaLecturaActual)

# Buscar alerta KM-criterio candidata o programar una de prueba
$candidata = @($alertas.alertas) | Where-Object {
  $_.criterio -eq "KILOMETRAJE" -and $_.estado -in @("PROGRAMADA","PROXIMA","PENDIENTE")
} | Select-Object -First 1
Write-Host ("CANDIDATA_KM=" + $(if ($candidata) { "$($candidata.idAlerta) estado=$($candidata.estado) kmObj=$($candidata.kmObjetivo)" } else { "ninguna" }))

@{
  loginOk = $true
  vehiculos = @($veh.vehiculos).Count
  alertas13 = @($alertas.alertas).Count
  kmActual = $ctxVeh.kmActual
  candidataId = $candidata.idAlerta
  candidataEstado = $candidata.estado
  candidataKm = $candidata.kmObjetivo
} | ConvertTo-Json | Set-Content "$outDir\cierre_probe.json" -Encoding utf8
Write-Host "PROBE_OK"
