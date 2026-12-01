# Plan independiente: respaldos de archivos privados (Supabase Storage)

**Alcance separado del backup PostgreSQL/Neon.** Este documento no modifica buckets, permisos ni descarga objetos de usuarios.

## Qué usa MyCar hoy

| Recurso | Configuración típica | Contenido |
|---|---|---|
| Bucket fotos | `mycar-fotos-privadas` (`MYCAR_FOTOS_SUPABASE_BUCKET`) | Fotos de perfil / vehículo |
| Bucket documentos | `mycar-documentos-privados` (`MYCAR_DOCUMENTOS_SUPABASE_BUCKET`) | Evidencias documentales (SOAT, TIVE, soporte, etc.) |
| Modo | `mycar.fotos.modo` / documentos → `supabase` en prod; `fake` en local | |

Referencias en Neon (esquema `mycar`), no el binario:

- `vehiculo.foto_storage_object_key`
- `soat.storage_object_key`, `tive.storage_object_key`
- Tablas de soporte / perfil con `storage_object_key` / `foto_storage_object_key`

El **pg_dump semanal de Neon recupera las claves y metadatos** (content_type, tamaño, etc. cuando existen), **pero no los bytes** en Supabase Storage.

## Respaldo actual de objetos

- **No hay** pipeline en este repo que haga snapshot periódico de los buckets privados de Supabase.
- Supabase puede ofrecer PITR/backups de proyecto según plan contratado (verificar en dashboard del proyecto); eso es **independiente** del workflow `mycar-backup-neon`.
- Eliminación de vehículo ya limpia keys en DB y objetos asociados vía DAO (no es backup).

## Hueco de recuperación

| Capa | ¿Neon dump la cubre? |
|---|---|
| Filas y FKs | Sí |
| Object keys / content_type / tamaños | Sí (si estaban en DB) |
| Bytes de fotos/PDFs en Storage | **No** |
| Políticas RLS / bucket config | No (infra Supabase) |

Escenario: restaurar solo Neon en Postgres desechable → la app “sabe” qué keys existían, pero `storage.from(bucket).download(key)` fallará si el objeto ya no está en Supabase.

## Estado por fases

| Fase | Estado | Doc |
|---|---|---|
| S0 inventario código | Hecho | `BACKUP_SUPABASE_DISENO_S0_S1.md` |
| S1 diseño local 4+1 | Aprobado | idem |
| S2 scripts + pruebas sintéticas | Hecho (tarea OFF, sin datos reales) | `BACKUP_SUPABASE_S2.md` |
| S3 restore drill lab | Pendiente autorización | — |

Vault: `C:\Proyectos\MyCarSecure\SupabaseStorage\` (sin R2; costo $0).  
Task: `MyCar-SupabaseBackup-Sync` domingo 12:00 — **desactivada** hasta OK.

## Restricciones

- No descargar ni publicar fotografías/documentos reales de usuarios en Issues/PRs.
- No mezclar blobs con el artifact `.sql.age` de Neon.
- No rotar secretos Supabase desde este plan sin procedimiento aparte.
- No modificar Workers Cloudflare existentes para este fin sin diseño revisado.

## Relación con el backup Neon actual

El workflow Neon permanece la fuente de verdad del **esquema y datos relacionales**.  
Este plan cubre la **capa de objetos**. Ambos son necesarios para una recuperación completa de la experiencia con fotos/docs.
