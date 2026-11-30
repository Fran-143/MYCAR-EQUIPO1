[CmdletBinding()]
param(
    [int]$Puerto = 8081,
    # Académico local: alinea con Android Debug (política local-academic = 1.0). Producción: versión legal aprobada.
    [string]$VersionPrivacidad = "1.0"
)
$ErrorActionPreference = "Stop"
$raizMyCar = Split-Path -Parent $PSScriptRoot
# Carga ../.env al proceso del proceso (SMTP, Postgres, etc.). Spring también importa el archivo;
# esto evita quedarse en defaults si el import relativo falla según el cwd.
$archivoEnvMyCar = Join-Path $raizMyCar ".env"
if (Test-Path -LiteralPath $archivoEnvMyCar) {
    Get-Content -LiteralPath $archivoEnvMyCar | ForEach-Object {
        if ($_ -match '^\s*#' -or $_ -notmatch '=') { return }
        $clave, $valor = $_.Split('=', 2)
        Set-Item -Path ("Env:" + $clave.Trim()) -Value $valor.Trim()
    }
    Write-Host "Variables de .env cargadas (correo SMTP / Postgres)."
} else {
    Write-Host "Sin .env en la raiz: mail en modo desarrollo por defecto."
}
# Clave solo para DESARROLLO LOCAL. Se conserva fuera del repositorio y nunca se imprime.
$directorioClaveMyCar = Join-Path $env:LOCALAPPDATA "MyCar\desarrollo-local"
$archivoClaveMyCar = Join-Path $directorioClaveMyCar "autenticacion.properties"
if (!(Test-Path -LiteralPath $archivoClaveMyCar)) {
    New-Item -ItemType Directory -Path $directorioClaveMyCar -Force | Out-Null
    $bytesMyCar = New-Object byte[] 32
    $rngMyCar = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rngMyCar.GetBytes($bytesMyCar) } finally { $rngMyCar.Dispose() }
    $contenidoMyCar = "mycar.auth.jwt-secret-base64=" + [Convert]::ToBase64String($bytesMyCar) + "`n"
    [System.IO.File]::WriteAllText($archivoClaveMyCar, $contenidoMyCar, (New-Object System.Text.UTF8Encoding($false)))
    [Array]::Clear($bytesMyCar,0,$bytesMyCar.Length)
    $contenidoMyCar = $null
}
if ($VersionPrivacidad -match '[\r\n]') { throw "Versión de privacidad inválida." }
# Perfil de ejecución efímero. Las duraciones son de prueba local, no una política de despliegue.
$configMyCar = @{
    "spring.config.additional-location" = "file:" + $archivoClaveMyCar.Replace('\','/')
    # TTL amplio en local: PT5M hacía caducar el access en pruebas y RF17 quedaba como "sin conexión".
    "mycar.auth.access-ttl" = "PT2H"
    "mycar.auth.session-ttl" = "P1D"
    "server.port" = $Puerto
    "mycar.rf17.api-habilitada" = "true"
    "mycar.rf18.api-habilitada" = "true"
    "mycar.rf22.api-habilitada" = "true"
    "mycar.rf34.api-habilitada" = "true"
}
if ($VersionPrivacidad) { $configMyCar["mycar.registro.privacidad.version-vigente"] = $VersionPrivacidad }
$entornoAnteriorMyCar = $env:SPRING_APPLICATION_JSON
$ubicacionAnteriorMyCar = Get-Location
try {
    $env:SPRING_APPLICATION_JSON = $configMyCar | ConvertTo-Json -Compress
    Set-Location (Join-Path $raizMyCar "backend")
    Write-Host "Backend local en puerto $Puerto. Clave fuera de Git; no compartir ese archivo."
    if ($VersionPrivacidad) {
        Write-Host "RF01 registro habilitado (privacidad v$VersionPrivacidad). Para solo login: -VersionPrivacidad ''"
    } else {
        Write-Host "RF01 deshabilitado: login con cuentas existentes. Indica -VersionPrivacidad para crear cuentas."
    }
    & .\mvnw.cmd spring-boot:run
    if ($LASTEXITCODE -ne 0) { throw "El backend terminó con error." }
} finally {
    $env:SPRING_APPLICATION_JSON = $entornoAnteriorMyCar
    Set-Location $ubicacionAnteriorMyCar
}
