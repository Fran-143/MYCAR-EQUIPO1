-- =============================================================================
-- MyCar FASE M2 — Policies SELECT solo para usuario de respaldo (opción A′)
-- =============================================================================
-- COSTO $0 · Free · No usa service_role en el PC del operador.
--
-- ANTES DE EJECUTAR:
--   1. Sustituye TODAS las ocurrencias de:
--        00000000-0000-0000-0000-000000000000
--      por el User UID real del usuario backup (Authentication → Users).
--   2. Revisa en SQL Editor que el UUID quedó bien (formato xxxxxxxx-xxxx-...).
--   3. Ejecuta SOLO el bloque "APPLY" cuando lo autorices conscientemente.
--
-- EFECTO:
--   - El usuario backup (authenticated + ese uid) puede SELECT en
--     storage.objects de mycar-fotos-privadas y mycar-documentos-privados
--     → list + download vía API Storage.
--   - NO hay policies INSERT/UPDATE/DELETE para este diseño.
--   - MYCAR (Render con sb_secret_/service_role) BYPASSA RLS → sin cambio de app.
--
-- NO EJECUTAR desde CI ni desde scripts del agente sin OK explícito del operador.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- APPLY (descomentar / pegar en SQL Editor tras sustituir el UUID)
-- ---------------------------------------------------------------------------

CREATE POLICY mycar_backup_reader_select_objects
ON storage.objects
FOR SELECT
TO authenticated
USING (
  auth.uid() = '00000000-0000-0000-0000-000000000000'::uuid
  AND bucket_id IN (
    'mycar-fotos-privadas',
    'mycar-documentos-privados'
  )
);

-- Opcional: solo si tras APPLY el list falla por metadatos de bucket.
-- Dejar comentado en la primera pasada de M2.
-- CREATE POLICY mycar_backup_reader_select_buckets
-- ON storage.buckets
-- FOR SELECT
-- TO authenticated
-- USING (
--   auth.uid() = '00000000-0000-0000-0000-000000000000'::uuid
--   AND name IN (
--     'mycar-fotos-privadas',
--     'mycar-documentos-privados'
--   )
-- );

-- Verificación inmediata (solo lectura):
-- SELECT policyname, tablename, cmd, roles, qual
-- FROM pg_policies
-- WHERE schemaname = 'storage' AND policyname LIKE 'mycar_backup%';

-- =============================================================================
-- ROLLBACK (ejecutar si M3 falla o quieres retirar el acceso del backup user)
-- =============================================================================
-- DROP POLICY IF EXISTS mycar_backup_reader_select_objects ON storage.objects;
-- DROP POLICY IF EXISTS mycar_backup_reader_select_buckets ON storage.buckets;
-- Luego en Dashboard Auth: opcional ban/delete usuario backup + revoke sessions.
