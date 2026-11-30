# Matriz de pruebas 1.0.29

| Área | Automático | Samsung UI | Backend tip local | Backend Render prod | Estado |
|------|------------|------------|-------------------|---------------------|--------|
| No-regresión 53 archivos | Revisado | — | — | — | OK clasificación |
| Pre-deploy Maven | **127 run / 0 fail / 6 skip** | — | Tip | — | APROBADO |
| IDOR unitario | **11 nested PASS** (+ suite 108 previa) | — | Tip | — | APROBADO unitario |
| IDOR HTTP aislado | Procedimiento listo | — | Dep: `MYCAR_TEST_JDBC_*` | Prohibido sin OK | PENDIENTE |
| MFA integración | 5 skipped (sin JDBC) | — | Tip | — | PENDIENTE JDBC |
| Install -r | — | Success 99→101 | — | — | OK físico |
| Inicio/vehículos/km | — | OK evidencias | — | Consume API UP | OK observado |
| Historial/mantenimiento | — | OK | — | OK observado | OK observado |
| Alertas UI | — | OK | — | OK observado | OK observado |
| Notifs internas | — | OK bandeja | — | OK observado | OK observado |
| Sandbox Premium | — | PREMIUM_SANDBOX_ACTIVA | Conservado | Activo | OK observado |
| Prueba 14d ciclo | Código | No forzado | Conservado | — | PENDIENTE cuenta ficticia |
| Push FCM controlado | — | No forzado | Fix outbox en tip | **Fix no desplegado** | PENDIENTE post-deploy |
| Eliminación + no fantasma | Unit outbox | No destructivo | Fix en tip | **Fix no desplegado** | PENDIENTE post-deploy |
| Supabase persistente | Código + rechazo fake | No subida | — | **No confirmado Dashboard** | PENDIENTE humano |
| Registro/OTP UI | — | No nueva cuenta | Conservado | — | PENDIENTE (manual) |
| MFA admin prod | Código | No | Tip | — | PENDIENTE post-deploy |
| Health Render | — | — | — | UP (`mycar-backend-1dxi`) | OK |
| Deploy tip → Render | — | — | — | **No ejecutado** | PENDIENTE autorización |
