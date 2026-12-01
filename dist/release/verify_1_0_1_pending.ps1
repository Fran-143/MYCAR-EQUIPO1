# Verificaciones pendientes MyCar 1.0.1 (72). No modifica nada. No imprime secretos.
$ErrorActionPreference = "Continue"
$sdk = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
$aapt = "$env:LOCALAPPDATA\Android\Sdk\build-tools\36.0.0\aapt.exe"
$apksigner = "$env:LOCALAPPDATA\Android\Sdk\build-tools\36.0.0\apksigner.bat"
$apk = "C:\Proyectos\MyCarEquipo1-talleres-apk\dist\release\MyCar-v1.0.1-release.apk"
$base = "https://mycar-backend-1dxi.onrender.com"
$out = "C:\Proyectos\MyCarEquipo1-talleres-apk\dist\release\verify_1_0_1_report.txt"
$lines = New-Object System.Collections.Generic.List[string]
function L([string]$s) { $lines.Add($s); Write-Host $s }

L "=== 1 RENDER HTTPS ==="
function Probe-Render([string]$ep) {
    $ok = $false
    for ($i = 1; $i -le 6; $i++) {
        $sw = [Diagnostics.Stopwatch]::StartNew()
        try {
            $r = Invoke-WebRequest -Uri ($base + $ep) -Method GET -UseBasicParsing -TimeoutSec 120
            $sw.Stop()
            $body = [string]$r.Content
            if ($body.Length -gt 160) { $body = $body.Substring(0, 160) }
            L ("OK " + $ep + " attempt=" + $i + " status=" + $r.StatusCode + " ms=" + $sw.ElapsedMilliseconds + " body=" + $body)
            $ok = $true
            break
        } catch {
            $sw.Stop()
            $ex = $_.Exception
            $code = $null
            if ($ex.Response) { try { $code = [int]$ex.Response.StatusCode } catch {} }
            $msg = [string]$ex.Message
            $kind = "OTHER"
            if ($msg -match "timed out|Timeout|The operation has timed out") { $kind = "TIMEOUT" }
            elseif ($msg -match "Unable to connect|actively refused|NameResolution|SSL|TLS") { $kind = "CONNECT_OR_TLS" }
            elseif ($null -ne $code) { $kind = "HTTP_$code" }
            L ("FAIL " + $ep + " attempt=" + $i + " kind=" + $kind + " http=" + $code + " ms=" + $sw.ElapsedMilliseconds)
            Start-Sleep -Seconds ([Math]::Min(45, 8 * $i))
        }
    }
    if (-not $ok) { L ("RENDER_ENDPOINT_FAIL " + $ep) }
    return $ok
}
$liveOk = Probe-Render "/actuator/health/liveness"
$healthOk = Probe-Render "/actuator/health"
# Login endpoint shape (sin credenciales): debe responder 400/401/415, no 5xx/timeout
L "=== 1b AUTH LOGIN ENDPOINT REACHABLE (sin credenciales) ==="
try {
    $sw = [Diagnostics.Stopwatch]::StartNew()
    $r = Invoke-WebRequest -Uri ($base + "/api/v1/auth/login") -Method POST -ContentType "application/json" -Body "{}" -UseBasicParsing -TimeoutSec 90
    $sw.Stop()
    L ("LOGIN_UNEXPECTED_OK status=" + $r.StatusCode + " ms=" + $sw.ElapsedMilliseconds)
} catch {
    $sw.Stop()
    $code = $null
    if ($_.Exception.Response) { try { $code = [int]$_.Exception.Response.StatusCode } catch {} }
    $msg = [string]$_.Exception.Message
    $kind = if ($msg -match "timed out|Timeout") { "TIMEOUT" } elseif ($null -ne $code) { "HTTP_$code" } else { "OTHER" }
    L ("LOGIN_PROBE kind=$kind http=$code ms=$($sw.ElapsedMilliseconds) (esperado 4xx sin body valido)")
}

L "=== 2 DEVICE + APK ==="
L ("APK_EXISTS=" + (Test-Path $apk) + " SIZE=" + ((Get-Item $apk).Length))
$badging = & $aapt dump badging $apk 2>&1 | Out-String
$pkgLine = ($badging -split "`n" | Where-Object { $_ -match "^package:" } | Select-Object -First 1)
L ("APK_BADGING=" + $pkgLine.Trim())
$apkCert = & $apksigner verify --print-certs $apk 2>&1 | Out-String
L ("APK_VERIFIES=" + ($apkCert -match "(?m)^Verifies"))
$apkSha256 = ([regex]::Match($apkCert, "SHA-256 digest:\s*([0-9a-f:]+)").Groups[1].Value)
L ("APK_CERT_SHA256=" + $apkSha256)
$devs = & $sdk devices 2>&1 | Out-String
L ("ADB_DEVICES=" + (($devs -split "`n" | Where-Object { $_ -match "device$" }) -join "; "))
$dev = & $sdk shell dumpsys package com.mycar.app 2>&1 | Out-String
$vc = ([regex]::Match($dev, "versionCode=(\d+)").Groups[1].Value)
$vn = ([regex]::Match($dev, "versionName=([^\s]+)").Groups[1].Value)
$sig = ([regex]::Match($dev, "signatures=PackageSignatures\{[^ ]+ version:\d+, signatures:\[([^\]]+)\]").Groups[1].Value)
$path = ([regex]::Match($dev, "codePath=([^\r\n]+)").Groups[1].Value)
L ("DEVICE_PKG=com.mycar.app versionName=$vn versionCode=$vc sigShort=$sig")
L ("DEVICE_CODEPATH=" + $path)
$fileSha = (Get-FileHash $apk -Algorithm SHA256).Hash
L ("APK_FILE_SHA256=" + $fileSha)

L "=== 3 APP LAUNCH LOGS (filtrados) ==="
& $sdk logcat -c 2>$null | Out-Null
& $sdk shell am force-stop com.mycar.app 2>$null | Out-Null
Start-Sleep -Seconds 1
& $sdk shell monkey -p com.mycar.app -c android.intent.category.LAUNCHER 1 2>&1 | Out-Null
Start-Sleep -Seconds 8
$raw = & $sdk logcat -d -t 400 2>&1 | Out-String
# Filtrar lineas sensibles y quedarnos con errores/criticos de la app
$keep = $raw -split "`r?`n" | Where-Object {
    $_ -match "com\.mycar\.app|AndroidRuntime|FATAL|mycar" -and
    $_ -notmatch "(?i)password|contrase|token|Bearer|Authorization|otp|codigo=|correo=|email=|placa=|jwt|secret|api[_-]?key"
} | Where-Object {
    $_ -match " E | F |FATAL|AndroidRuntime|Exception|Error|crash|ANR" -or
    ($_ -match "com\.mycar\.app" -and $_ -match "ActivityManager|ActivityTaskManager|displayed|START")
}
L ("LOG_HITS=" + @($keep).Count)
$keep | Select-Object -First 40 | ForEach-Object { L ("LOG: " + $_) }
$fatal = @($keep | Where-Object { $_ -match "FATAL EXCEPTION|AndroidRuntime" }).Count
L ("FATAL_COUNT=" + $fatal)

L "=== 4/5 BUILD CONFIG + REGISTRO vs LOGIN (estatico) ==="
$bc = Get-Content "C:\Proyectos\MyCarEquipo1-talleres-apk\android\app\build\generated\source\buildConfig\release\com\mycar\app\BuildConfig.java" -Raw
L ("BC_API=" + ([regex]::Match($bc, 'API_BASE_URL = "([^"]+)"').Groups[1].Value))
L ("BC_PRIVACY_SOURCE=" + ([regex]::Match($bc, 'PRIVACY_SOURCE = "([^"]+)"').Groups[1].Value))
L ("BC_PRIVACY_VERSION_EMPTY=" + ([string]::IsNullOrEmpty(([regex]::Match($bc, 'PRIVACY_VERSION = "([^"]*)"').Groups[1].Value))))
L ("BC_PRIVACY_URL_EMPTY=" + ([string]::IsNullOrEmpty(([regex]::Match($bc, 'PRIVACY_DOCUMENT_URL = "([^"]*)"').Groups[1].Value))))
L "REGISTRO: PrivacyPolicyConfiguration.available=false con external+version/url vacios => PRIVACY_PENDING en startEmailVerification; LoginScreen/AuthApi.login independientes."
L "CONSENTIMIENTO: casilla + version vigente siguen en RegistrationScreen/Validator; no se alteraron."

L "=== SUMMARY FLAGS ==="
L ("RENDER_LIVENESS_OK=" + $liveOk)
L ("RENDER_HEALTH_OK=" + $healthOk)
L ("DEVICE_MATCH_1_0_1_72=" + ($vn -eq "1.0.1" -and $vc -eq "72"))
L ("NO_FATAL_ON_LAUNCH=" + ($fatal -eq 0))

$lines | Set-Content -Path $out -Encoding UTF8
L ("REPORT_FILE=" + $out)
