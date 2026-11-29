# Supabase Storage — verificado en Dashboard (propietario)

**Fecha de confirmación:** 2026-11-29  
**Fuente:** Supabase Dashboard (propietario) + Render Environment (propietario).

## Modos Render (confirmados)

| Variable | Valor |
|----------|--------|
| `MYCAR_FOTOS_MODO` | `supabase` |
| `MYCAR_DOCUMENTOS_MODO` | `supabase` |

## Buckets (existencia + privacidad)

| Bucket | Existe | Public bucket | Límite / tipos (Dashboard) |
|--------|--------|---------------|----------------------------|
| `mycar-fotos-privadas` | **Sí** | **Desactivado (PRIVATE)** | 5 MB · JPG/PNG |
| `mycar-documentos-privados` | **Sí** | **Desactivado (PRIVATE)** | 10 MB · JPG/PNG/PDF |

**Estado pre-deploy:** existencia y privacidad = **VERIFICADAS** vía Dashboard.

## Qué NO cubre esta comprobación

- Subida / lectura autorizada E2E  
- Persistencia tras reinicio de app  
- Eliminación de objetos en Storage  
- IDOR HTTP live A≠B sobre archivos  

Esas pruebas quedan en el checklist **post-deploy** (`CHECKLIST_POST_DEPLOY_1.0.29.md`).

## Conservación

APK MyCar **1.0.29 / 101** · Crear cuenta · OTP · sandbox · P14D · reglas de negocio: **sin cambios**.  
Deploy candidato: `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682` · Rollback: `48c65fadc016736d882fb770648510d0f19d11cf`.  
**Despliegue no ejecutado** (falta autorización expresa).
