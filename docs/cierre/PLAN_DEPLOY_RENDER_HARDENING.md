# Plan de despliegue Render (hardening desde 1.0.27) — SIN EJECUTAR

**Estado:** preparado / **no aplicado** a producción sin autorización.

## Trío propuesto (cuando se autorice)

| Pieza | Valor |
|-------|-------|
| Código backend+Android | rama `cierre/desde-1.0.27-hardening` tip |
| APK candidata | 1.0.29 / versionCode **101** |
| Backend Render | desplegar **esta** rama (no mezclar con tip no auditado de otras ramas) |

## Checklist pre-deploy (humano)

1. Confirmar env: `MYCAR_FCM_*`, cron secret, MFA, Neon.  
2. Preferir `MYCAR_FOTOS_MODO=supabase` (+ secretos); si permanece fake, `rechazar-fake-en-hosting=true` ya evita falsa persistencia.  
3. `MYCAR_FCM_PROBAR_HABILITADO` ausente o false.  
4. Sandbox / P14D **no** desactivar.  
5. Health UP + Worker CF `*/8` + drain FCM.  
6. Smoke: registro, login, 1 vehículo, alerta, push, eliminación (sin fantasma).  
7. **No** publicar GitHub Release ni tocar v1.0.8 / draft v1.0.27 sin OK.

## Rollback

Redeploy commit previo conocido de `deploy/render-free`; APK: no forzar downgrade si Samsung ya tiene vc≥101.
