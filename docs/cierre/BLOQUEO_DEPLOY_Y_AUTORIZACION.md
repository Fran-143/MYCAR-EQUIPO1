# Bloqueo de despliegue — acciones humanas

## Por qué NO se desplegó

1. **No hay autorización expresa** en este encargo para actualizar Render.  
2. **Supabase no confirmado** en Dashboard (`MYCAR_FOTOS_MODO` / `MYCAR_DOCUMENTOS_MODO` / buckets).  
3. IT MFA/Registro con Postgres desechable **pendiente** (Docker Desktop no estaba en ejecución).

## Qué ya está listo (no repetir)

- Rama `integracion/hardening-p1-sobre-render-free` @ `2b74ae1` publicada en origin.  
- Base prod `48c65fa` preservada.  
- Hardening P1 selectivo + tests unitarios/amplios PASS.  
- Samsung 1.0.29 intacto. Release 1.0.8 intacta.

## Autorizar en este orden

1. Confirmar Dashboard Supabase (solo modos/buckets, sin secretos).  
2. (Recomendado) Arrancar Docker Desktop y ejecutar `python scripts/test_rf02.py` + `MfaAdminIntegrationTest`.  
3. Escribir OK explícito: *desplegar `integracion/hardening-p1-sobre-render-free` @ `2b74ae1` en Render Free*.  
4. Tras smoke: opcional merge/PR hacia `deploy/render-free` **sin force-push**.
