$ErrorActionPreference = "Continue"
$ev = "C:\Proyectos\MyCarEquipo1-talleres-apk\evidencias\fcm_alertas_reales"
$adb = "C:\Users\3795f\AppData\Local\Android\Sdk\platform-tools\adb.exe"
$base = "https://mycar-backend-1dxi.onrender.com"
$j = Get-Content "$env:LOCALAPPDATA\MyCar\pruebas-alertas-prod-v34.json" -Raw | ConvertFrom-Json
$body = @{ correo=[string]$j.correo; contrasena=[string]$j.contrasena; idInstalacion=[guid]::NewGuid().ToString() } | ConvertTo-Json
try {
  $login = Invoke-RestMethod -Uri "$base/api/v1/auth/login" -Method POST -ContentType "application/json" -Body $body
  $h = @{ Authorization = "Bearer $($login.accessToken)" }
} catch { "LOGIN_FAIL"; exit 1 }
& $adb shell "input keyevent KEYCODE_WAKEUP"
& $adb shell "wm dismiss-keyguard" 2>$null
& $adb shell "settings put global zen_mode 0"
Start-Sleep 2
& $adb shell "cmd statusbar expand-notifications"
Start-Sleep 3
& $adb exec-out screencap -p > "$ev\40_shade_post_cron.png"
& $adb shell "uiautomator dump /sdcard/ui.xml" | Out-Null
& $adb pull /sdcard/ui.xml "$ev\40_shade_post_cron.xml" 2>$null | Out-Null
$texts = [regex]::Matches((Get-Content "$ev\40_shade_post_cron.xml" -Raw),'text="([^"]+)"') | ForEach-Object { $_.Groups[1].Value } | Where-Object { $_ }
($texts | Select-Object -Unique) | Set-Content "$ev\40_shade_texts.txt"
$hits = $texts | Where-Object { $_ -match 'SOAT|Mantenimiento|kilometraje|vencid|próximo|pendiente|Aceite|Recordatorio' }
"HITS=$($hits -join ' || ')" | Set-Content "$ev\40_shade_hits.txt"
& $adb shell "dumpsys notification --noredact" 2>$null | Select-String -Pattern "SOAT|Mantenimiento|kilometraje|android.title" | Out-String | Set-Content "$ev\40_dumpsys.txt"
try { (Invoke-RestMethod -Uri "$base/api/v1/notificaciones" -Headers $h) | ConvertTo-Json -Depth 5 | Set-Content "$ev\40_notifs_api.json" } catch {}
"DONE $(Get-Date -Format o)" | Set-Content "$ev\40_done.txt"
