# Espera a que Render acepte unidadTiempo=DIAS (post deploy 677e518).
$ErrorActionPreference = "Continue"
$base = "https://mycar-backend-1dxi.onrender.com"
$j = Get-Content "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json" -Raw | ConvertFrom-Json
$deadline = (Get-Date).AddMinutes(12)
$attempt = 0
while ((Get-Date) -lt $deadline) {
    $attempt++
    try {
        $loginBody = @{ correo = [string]$j.correo; contrasena = [string]$j.contrasena; idInstalacion = [guid]::NewGuid().ToString() } | ConvertTo-Json
        $login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $loginBody -TimeoutSec 90
        $token = [string]$login.accessToken
        $h = @{ Authorization = ("Bearer " + $token); "Content-Type" = "application/json" }
        $prog = @{
            idOperacion               = [guid]::NewGuid().ToString()
            codigoTipoMantenimiento   = "CAMBIO_ACEITE"
            criterio                  = "POR_TIEMPO"
            origenCalculo             = "DESDE_MANTENIMIENTO"
            unidadTiempo              = "DIAS"
            cantidadTiempo            = 1
            idMantenimientoReferencia = 35
            fechaBaseConfirmada       = "2026-11-25"
        } | ConvertTo-Json
        try {
            $r = Invoke-WebRequest -Uri "$base/api/v1/rf22/vehiculos/13/alertas" -Method POST -Headers $h -Body $prog -UseBasicParsing -TimeoutSec 90
            Write-Host "DEPLOY_OK attempt=$attempt status=$($r.StatusCode) body=$($r.Content)"
            exit 0
        } catch {
            $resp = $_.Exception.Response
            $txt = ""
            if ($resp) {
                $sr = New-Object System.IO.StreamReader($resp.GetResponseStream())
                $txt = $sr.ReadToEnd()
                $code = [int]$resp.StatusCode
            } else {
                $code = 0
                $txt = $_.Exception.Message
            }
            # Tras deploy: validacion DIAS OK; negocio puede devolver equivalente a id 66.
            if ($txt -match "ALERTA_EQUIVALENTE|BASES_CAMBIARON|OBJETIVO_NO_FUTURO|No se pudo guardar") {
                Write-Host "DEPLOY_OK_BIZ attempt=$attempt HTTP=$code BODY=$txt"
                exit 0
            }
            if ($txt -match "Revisa los datos de la alerta") {
                Write-Host "WAITING_OLD_API attempt=$attempt"
            } else {
                Write-Host "DEPLOY_MAYBE attempt=$attempt HTTP=$code BODY=$txt"
            }
        }
    } catch {
        Write-Host "WAIT_LOGIN attempt=$attempt err=$($_.Exception.Message)"
    }
    Start-Sleep -Seconds 25
}
Write-Host "TIMEOUT_DEPLOY"
exit 1
