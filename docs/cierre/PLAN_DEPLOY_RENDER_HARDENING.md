# Plan de despliegue Render (hardening desde 1.0.27) — SIN EJECUTAR

**Estado:** TÉCNICAMENTE PREPARADO / **no aplicado** sin autorización.  
**Documento maestro:** `PREPARACION_DEPLOY_BACKEND_1.0.29.md` · Informe: `INFORME_PREDEPLOY_1.0.29.md`

## Trío propuesto (cuando se autorice)

| Pieza | Valor |
|-------|-------|
| Código | rama `cierre/desde-1.0.27-hardening` tip (`925b424`+) |
| APK | 1.0.29 / versionCode **101** (ya en Samsung) |
| Render actual | `deploy/render-free` @ `48c65fa` → reemplazar por tip de cierre |

## Checklist pre-deploy (humano)

1. Confirmar Dashboard: fotos/docs supabase (ver `INSTRUCCIONES_SUPABASE_DASHBOARD.md`).  
2. `MYCAR_FCM_PROBAR_HABILITADO` ausente/false.  
3. Sandbox / P14D **no** desactivar.  
4. Anotar SHA pre-deploy (`48c65fa` u otro).  
5. Pre-tests locales PASS (127/0 + IDOR 11).  
6. OK explícito por escrito para deploy.  
7. **No** publicar Release; **no** tocar v1.0.8.

## Rollback

Redeploy SHA anotado (`48c65fa`). Mantener APK 1.0.29. Worker CF sin cambios salvo necesidad.

## Post-deploy

Smoke §5 de `PREPARACION_DEPLOY_BACKEND_1.0.29.md` (PENDIENTE hasta ejecutar).