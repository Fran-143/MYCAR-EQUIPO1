# Bloqueo de despliegue — acciones humanas

## Por qué aún NO se despliega

1. **Falta autorización expresa** para actualizar Render.

## Ya cerrado (no repetir)

- Modos `supabase` + buckets **PRIVATE** verificados en Dashboard (`SUPABASE_BUCKETS_VERIFICADOS_DASHBOARD.md`).  
- MFA IT 5/5 · vehículos/mantenimientos/IDOR PASS · APK 1.0.29/101 · Release 1.0.8 intacta.  
- Commit: **`7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`**.  
- Rollback: **`48c65fadc016736d882fb770648510d0f19d11cf`**.

## Para autorizar deploy

Escribir OK: *desplegar `integracion/hardening-p1-sobre-render-free` @ `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682` en Render Free*.  
Tras smoke: merge/PR a `deploy/render-free` sin force-push (opcional).  
Persistencia E2E fotos/docs: checklist post-deploy (pendiente hasta ejecutar).
