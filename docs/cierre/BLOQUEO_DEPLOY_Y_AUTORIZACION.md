# Bloqueo de despliegue — acciones humanas

## Por qué aún NO se despliega

1. **Falta autorización expresa** para actualizar Render.  
2. (Recomendado) Confirmar buckets **Private** + nombres esperados en Supabase Storage.  
3. (Opcional pre-deploy) Arrancar Docker Desktop → MFA/Registro IT + Postgres RF08.

**Modos** `MYCAR_FOTOS_MODO` / `MYCAR_DOCUMENTOS_MODO` = **supabase** — ya confirmados por el propietario (no reabrir).

## Listo (no repetir)

- Tip `19a5a02` · P1 + keepalive · 41 críticos PASS · Samsung 1.0.29 · Release 1.0.8  
- Veredicto técnico: **GO** (`PREDEPLOY_GO_NOGO_1.0.29.md`)

## Para autorizar deploy

Escribir OK: *desplegar `integracion/hardening-p1-sobre-render-free` @ `19a5a02` en Render Free*.  
Tras smoke: merge/PR a `deploy/render-free` sin force-push (opcional).