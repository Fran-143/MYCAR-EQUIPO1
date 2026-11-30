$ErrorActionPreference = "Stop"
$base = "https://mycar-backend-1dxi.onrender.com"
$j = Get-Content "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json" -Raw | ConvertFrom-Json
$loginBody = @{ correo = [string]$j.correo; contrasena = [string]$j.contrasena; idInstalacion = [guid]::NewGuid().ToString() } | ConvertTo-Json
$login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody
$token = [string]$login.accessToken
$token | Set-Content (Join-Path $PSScriptRoot ".jwt_qa.tmp") -NoNewline
$h = @{ Authorization = ("Bearer " + $token) }
$idVeh = 13
$lista = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas" -Headers $h
$hit = $lista.alertas | Where-Object { $_.idAlerta -eq 66 }
if (-not $hit) { Write-Host "MISSING_66"; $lista.alertas | ForEach-Object { Write-Host "a $($_.idAlerta) $($_.codigoTipo) $($_.estado) $($_.fechaObjetivo)" }; exit 1 }
Write-Host "OK66 tipo=$($hit.codigoTipo) estado=$($hit.estado) fechaObj=$($hit.fechaObjetivo)"
$det = Invoke-RestMethod -Uri "$base/api/v1/rf22/vehiculos/$idVeh/alertas/66" -Headers $h
Write-Host "DET unidad=$($det.unidadTiempo) cant=$($det.cantidadTiempo) base=$($det.fechaBase) obj=$($det.fechaObjetivo) origen=$($det.origenCalculo)"
