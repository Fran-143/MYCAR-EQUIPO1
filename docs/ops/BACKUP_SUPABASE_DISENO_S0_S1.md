# Supabase Storage backup — FASE S0 (inventario) + FASE S1 (diseño)

**Estado:** S0/S1 aprobados. Implementación S2 + pruebas sintéticas en `BACKUP_SUPABASE_S2.md`. **Sin descarga de blobs reales hasta nueva autorización.**  
**Política:** costo $0 · sin R2 · independiente del backup Neon · sin subir Storage a GitHub.

Documento base previo: `BACKUP_SUPABASE_PLAN.md`.

---

## FASE S0 — Inventario (código + docs; sin API productiva)

### Buckets configurados en MyCar

| Bucket (default) | Env / Spring | Contenido típico |
|---|---|---|
| `mycar-fotos-privadas` | `MYCAR_FOTOS_SUPABASE_BUCKET` / `mycar.fotos.supabase.bucket` | Fotos perfil y vehículo |
| `mycar-documentos-privados` | `MYCAR_DOCUMENTOS_SUPABASE_BUCKET` / `mycar.documentos.supabase.bucket` | SOAT, TIVE, soporte/VIN, incidencia, licencia |

Docs operativas: proyecto dashboard referenciado como **mycar-documentos** (`docs/soat_supabase_env.md`).  
Fotos pueden reutilizar URL/secret de documentos vía fallback env (`MYCAR_FOTOS_*` ← `MYCAR_DOCUMENTOS_*`).  
**Acción manual:** confirmar en Dashboard si ambos buckets viven en el **mismo** proyecto Supabase Free.

Privacidad esperada (no modificada aquí): buckets **PRIVATE**; cliente Android usa URLs firmadas emitidas por el backend; secret/service_role solo servidor.

### Tipología de archivos (validadores backend)

| Dominio | MIME | Tamaño máx. código |
|---|---|---|
| Fotos perfil/vehículo | `image/jpeg`, `image/png` | 5 MB |
| SOAT / docs imagen | imagen / PDF (reglas SOAT) | imagen ≤ 5 MB (PDF reglas propias) |
| TIVE / soporte | `image/jpeg`, `image/png`, `application/pdf` | 10 MB |
| Licencia (frontal/posterior) | jpeg/png/pdf | imagen ≤ 5 MB |
| Bucket docs (doc operacional) | jpeg/png/pdf | ≤ 10 MB (dashboard) |

### Prefijos de object keys

| Prefijo | Origen |
|---|---|
| `perfil/{idUsuario}/{uuid}.ext` | Fotos perfil |
| `vehiculos/{idUsuario}/{idVehiculo}/{uuid}.ext` | Fotos vehículo |
| `soat/{idUsuario}/{idVehiculo}/{temp\|idSoat}/…` | SOAT |
| `tive/…` (ver `RutasDocumentoTive`) | TIVE |
| `soporte/{idUsuario}/{idVehiculo}/…` y `soporte/{idUsuario}/incidencia/…` | Soporte / incidencia |
| `licencia/{idUsuario}/{idLicencia\|temp}/{frontal\|posterior}/…` | Licencia (frontal/posterior) |

### Tablas Neon con referencias a Storage (esquema `mycar`)

| Tabla | Columnas relevantes |
|---|---|
| `usuario` | `foto_storage_object_key`, `foto_content_type`, `foto_tamano_bytes` |
| `vehiculo` | `foto_storage_object_key`, `foto_content_type`, `foto_tamano_bytes` |
| `soat` | `storage_object_key`, `content_type`, `tamano_bytes`, `nombre_original` |
| `tive` | mismo patrón documentos |
| `solicitud_correccion_vin` (V33/V34) | `storage_object_key` (+ content_type / tamaño / nombre; evidencia opcional) |
| `solicitud_incidencia_general` (V45) | `storage_object_key`, `content_type`, `tamano_bytes`, `nombre_original` |
| `licencia_conducir` (V29) | `foto_frontal_key` / `foto_posterior_key` + content types / tamaños |

El **pg_dump Neon** ya conserva estas columnas; **no** los bytes en Supabase.

### Autenticación para backup de solo lectura

| Opción | Lectura Storage | Riesgo | Viable $0 sin tocar prod |
|---|---|---|---|
| **Service role / `sb_secret_` existente** (mismo que Render) | Sí (bypassa RLS) | Poder total (write/delete). Uso solo local, nunca en APK/GitHub | Sí, **si** se copia solo a un secreto local fuera del repo y el script **solo** llama list/download |
| Anon key + RLS | No sirve para listar todo el bucket privado | — | No |
| Rol SQL custom “storage read-only” | Ideal | Requiere cambios en proyecto Supabase | Posible después; **no** en S0 |
| Signed URLs por objeto | Necesita service role para firmar o keys en DB | Operación por objeto | Complementario al restore |

**Recomendación S1:** secret **local** `MYCAR_SUPABASE_BACKUP_SECRET` (lectura operativa vía API Storage list/download) apuntando al mismo proyecto; scripts con allowlist de métodos HTTP GET/POST list only; **prohibido** delete/upload en código. No regenerar secretos de Render. Ideal futuro: clave dedicada + políticas más estrictas sin ampliar superficie en prod hoy.

### Inventario cuantitativo (pendiente de tu Dashboard)

**No medido en esta fase** (restricción: no descargar / no llamar Storage prod).

Estimación de techo por plan Free (organización):

| Cuota Free | Valor | Implicación backup |
|---|---|---|
| File storage | **1 GB** | El mirror local cifrado ≤ ~1 GB de origen (+ overhead age) |
| Egress (uncached) | **5 GB / mes** | Full initial + incrementales deben caber aquí **junto** al tráfico de la app |
| Cached egress | **5 GB / mes** | Menos relevante para API service-role download |
| Max upload | 50 MB/archivo | Alineado con validadores MyCar (≤10 MB) |
| Overages Free | **No factura**; grace / restricción | Cumple política $0 si **no** hay tarjeta / no hay upgrade |

**Estimación de transferencia (diseño):**

- Peor caso teórico: full sync ≈ tamaño total Storage (≤ 1 GB) → consume hasta ~20% del egress mensual Free en un solo full.
- Incremental semanal típico (pocas fotos/docs nuevas): decenas de MB → holgado si se evita full recurrente.
- Control: hard cap configurable `MAX_EGRESS_BYTES_PER_RUN` (p.ej. 400–800 MB) + dry-run de inventario primero.

### Riesgos S0

1. Service role demasiado poderoso si el script falla abierto (mitigar: código allowlist + dry-run default OFF).  
2. Egress Free compartido con usuarios de la app → full backup en hora pico puede empujar límites.  
3. Object keys contienen `idUsuario` / `idVehiculo` → PII estructural; logs públicos deben hashear/truncar keys.  
4. Archivos borrados en Supabase tras eliminación de vehículo → el backup local debe **retener** blobs referenciados por snapshots.  
5. Dos buckets / posible un solo proyecto → un solo secret; inventario debe etiquetar `bucket`.  
6. No hay hoy conteo real de objetos → no autorizar full download hasta inventario metadatos.

---

## FASE S1 — Arquitectura propuesta (local, $0)

### Raíz

```text
C:\Proyectos\MyCarSecure\SupabaseStorage\   # fuera de Git; ACL como el vault Neon
  config\          # opcional: rutas no secretas (NUNCA secrets)
  objects\         # content-addressed: sha256[0:2]/sha256.age
  snapshots\
    weekly\        # manifiesto .json.age + índice
    monthly\
  state\           # cursor incremental, last_success (sin PII en claro)
  registry\        # sync_log (sin tokens ni nombres originales de usuario)
  quarantine\      # fallos de integridad
```

Clave age: **reutilizar** o dedicada bajo `C:\Users\3795f\MyCarSecure\` (nunca dentro de `SupabaseStorage\objects` en claro).  
Neon vault existente **no se mezcla** con blobs.

### Flujo

1. **Dry-run / inventario:** `storage.list` por bucket → manifiesto candidato (keys, size, updated_at, etag) **sin** download de cuerpo.  
2. **Full inicial (autorizado):** para cada objeto nuevo → download → SHA-256 → `age -r RECIPIENT` → `objects/xx/sha.age`; escribir snapshot weekly.  
3. **Incremental:** list + comparar con índice local; solo descargar nuevos/cambiados (size/etag/updated_at).  
4. **Deleted-in-cloud:** marcar `tombstone` en snapshot; **no** borrar `objects/*.age` mientras algún weekly/monthly retenido lo referencie.  
5. **Retención 4+1:** 4 manifiestos weekly + 1 monthly; GC de objetos solo si refcount=0 **y** verificación SHA de survivors.  
6. **Idempotencia:** mismo SHA → no re-descargar; mismo snapshot stamp → skip.  
7. **Reanudación:** checkpoint por key en `state/`; reintentos con backoff; límite egress por run.  
8. **Éxito:** solo si manifiesto cifrado + todos los objetos referenciados existen y SHA coinciden.  
9. **Task Scheduler (S2):** domingo **12:00** local (2 h después del sync Neon 10:00), `StartWhenAvailable=true`, mutex, desactivado hasta OK.

### Credenciales requeridas (nombres; valores solo en tu máquina)

| Nombre propuesto | Uso |
|---|---|
| `MYCAR_SUPABASE_BACKUP_URL` | Project URL |
| `MYCAR_SUPABASE_BACKUP_SECRET` | service/sb_secret **solo local** |
| `MYCAR_SUPABASE_BACKUP_BUCKETS` | `mycar-fotos-privadas,mycar-documentos-privados` |
| `AGE_RECIPIENT` (existente o dedicado) | Cifrado local de blobs/manifiestos |

No GitHub Actions para blobs. No secrets en el repo.

### Qué no hace este diseño

- No altera Neon backup / watchdog / Task Neon.  
- No usa R2 ni GitHub Artifacts para fotos/PDFs.  
- No modifica RLS ni buckets.  
- No restaura a producción.

---

## Acciones manuales tuyas (antes de S2)

1. Dashboard Supabase → confirmar buckets privados y proyecto Free.  
2. Anotar (privado) storage used GB y egress del mes (Usage).  
3. Confirmar si fotos y documentos comparten el mismo proyecto.  
4. **No** crear todavía secretos de backup hasta aprobar S1.  
5. Autorizar explícitamente: (a) implementación S2, (b) inventario metadatos API, (c) primer download real.

## Pendiente de autorización

- [ ] Aprobar diseño S1  
- [ ] Autorizar scripts S2 (desactivados por defecto)  
- [ ] Autorizar inventario list-only (metadatos)  
- [ ] Autorizar primer full/incremental real  
- [ ] Autorizar restore drill laboratorio (S3)
