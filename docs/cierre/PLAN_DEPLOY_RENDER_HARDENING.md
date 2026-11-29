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

1. Render: redeploy commit previo conocido de `deploy/render-free` (anotar SHA antes del deploy).  
2. APK: no forzar downgrade si Samsung ya tiene vc≥101; conservar 1.0.27 original en `evidencias/cierre/MyCar-1.0.27-from-samsung-base.apk`.  
3. Worker CF: no cambiar cron sin plan; keep-alive `*/8` debe seguir.

## Precondiciones de validación 1.0.29 (antes de autorizar)

- [ ] Suite IDOR unitaria PASS (hecho en tip)  
- [ ] Health UP  
- [ ] Confirmar `MYCAR_FOTOS_MODO` / documentos en dashboard (humano)  
- [ ] E2E Samsung 1.0.29 checklist PASS  
- [ ] OK explícito por escrito para deploy
