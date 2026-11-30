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

## Propuesta (sin implementar aquí)

Fase S0 — inventario (solo metadatos, sin descargar blobs)

1. Listar buckets privados reales en el proyecto Supabase (dashboard).
2. Contar objetos y tamaño aproximado (dashboard o API service role en entorno controlado).
3. Confirmar que prod usa los nombres `mycar-fotos-privadas` / `mycar-documentos-privados`.

Fase S1 — snapshot cifrado off-site (diseño)

1. Job **separado** (no mezclar con `mycar-backup-neon`) con autorización explícita.
2. Usar service role **solo lectura** Storage, scoped si es posible.
3. Exportar objetos a tarball o mirror S3/R2 **cifrado** (age o SSE-C), prefijos `fotos/` y `documentos/`.
4. Retención propia (p.ej. 2 semanales + 1 mensual) — **bucket distinto** del de dumps SQL.
5. Evidence: conteo de objetos, bytes totales, SHA del manifiesto — **sin** nombres de archivo de usuario en logs públicos.
6. Dry-run y off por defecto; sin crear buckets de pago sin OK.

Fase S2 — restore drill

1. Restaurar Neon en Postgres desechable.
2. Restaurar un **subconjunto sintético** de objetos a un bucket de laboratorio.
3. Verificar que keys de DB resuelven; no usar datos reales de usuarios en demos públicas.

## Restricciones

- No descargar ni publicar fotografías/documentos reales de usuarios en Issues/PRs.
- No mezclar blobs con el artifact `.sql.age` de Neon.
- No rotar secretos Supabase desde este plan sin procedimiento aparte.
- No modificar Workers Cloudflare existentes para este fin sin diseño revisado.

## Relación con el backup Neon actual

El workflow Neon permanece la fuente de verdad del **esquema y datos relacionales**.  
Este plan cubre la **capa de objetos**. Ambos son necesarios para una recuperación completa de la experiencia con fotos/docs.
