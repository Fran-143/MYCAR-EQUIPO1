# Instrucciones exactas — verificar Supabase en Render (humano)

**No compartir secretos en chat ni commits.**

## Pasos

1. https://dashboard.render.com → servicio **mycar-backend** (URL pública: `https://mycar-backend-1dxi.onrender.com/`).  
2. pestaña **Environment**.  
3. Verificar (solo lectura / captura local privada):

| Variable | Valor esperado |
|----------|----------------|
| `MYCAR_FOTOS_MODO` | `supabase` |
| `MYCAR_DOCUMENTOS_MODO` | `supabase` |
| `MYCAR_FOTOS_SUPABASE_BUCKET` | `mycar-fotos-privadas` (o bucket privado acordado) |
| `MYCAR_DOCUMENTOS_SUPABASE_BUCKET` | `mycar-documentos-privados` |
| `MYCAR_FOTOS_SUPABASE_URL` / `SECRET` | presentes (o caen a DOCUMENTOS_*) |
| `MYCAR_DOCUMENTOS_SUPABASE_URL` / `SECRET` | presentes |

4. Si `MODO=fake` o vacío efectivo:  
   - Con tip 1.0.29 backend, las subidas en hosting **deben fallar con mensaje claro** (no fingir persistencia).  
   - Para activar persistencia: set `supabase` + secretos (autorización); **no** quitar UI de fotos.  
5. En Supabase Storage: buckets **Private**.  
6. Reportar al equipo solo: `FOTOS_MODO=…`, `DOCUMENTOS_MODO=…`, `buckets_ok=sí/no` — sin URLs ni secrets.

## Resultado a registrar

- [ ] Confirmado supabase fotos  
- [ ] Confirmado supabase documentos  
- [ ] Buckets privados OK  
- [ ] Pendiente / fake detectado → acción autorizada: ________
