# Estado FCM Samsung — pausa por sesión

Fecha: 2026-11-25

## Hecho sin login adb
- Device RFCX406KNYW connected, unlocked
- APK priorizada: com.mycar.app versionCode=64 (general, capturas ON, Render URL)
- Hotfix v63 también instalada
- Canal mycar_alertas: presente (ambos paquetes)
- POST_NOTIFICATIONS: granted=true
- Sesión activa: Hola Fran (general v64)
- PushTokenSync: registro token OK + RF48 CONCEDIDO (logcat)
- Render /probar con cuenta pruebas-alertas-prod-v34: HTTP 200 tokens=0
  → el token del teléfono pertenece a Fran, NO a la cuenta prod de prueba

## Bloqueo
No se puede completar /probar→recepción hasta que el Samsung use la misma cuenta
con la que se autentica la prueba (o se autorice usar la sesión Fran como cuenta de prueba).

No se tecleará contraseña por adb (corrupción previa).

## Pedido al propietario
1. En MyCar general v64: cerrar sesión
2. Iniciar sesión UNA vez con la cuenta de prueba autorizada (la de pruebas-alertas-prod / Render)
3. Aceptar notificaciones si el sistema lo pide
4. Avisar — Cursor continúa /probar + capturas FG/BG/recientes/lock/tap automáticamente
