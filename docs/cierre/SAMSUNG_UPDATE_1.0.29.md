# Actualización Samsung → MyCar 1.0.29 (preparada, no ejecutada)

Dispositivo detectado: Samsung SM_A356E (`RFCX406KNYW`).  
Actualmente: **1.0.27 / vc 99** (APK original SHA `0538A901…` recuperada).

## Comando de actualización (sin desinstalar / sin borrar datos)

```powershell
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
& $adb devices -l
& $adb install -r "C:\Proyectos\MyCar-hardening-1027\android\app\build\outputs\apk\release\app-release.apk"
& $adb shell dumpsys package com.mycar.app | Select-String "versionName=|versionCode="
```

Esperado tras instalar: `versionName=1.0.29` `versionCode=101`.

## No hacer

- `adb uninstall`
- `pm clear`
- Downgrade a vc &lt; 101 si ya se instaló 101
