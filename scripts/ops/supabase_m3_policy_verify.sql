-- =============================================================================
-- MyCar M3 — verificación SOLO LECTURA de policies Storage (cierre)
-- Pegar en SQL Editor. No modifica nada. No pegar resultados con UUID en el chat.
-- =============================================================================

-- 1) Policy de backup: debe ser SELECT + ambos buckets + with_check NULL
SELECT
  policyname,
  tablename,
  cmd,
  roles,
  (qual ILIKE '%mycar-fotos-privadas%'
   AND qual ILIKE '%mycar-documentos-privados%') AS both_buckets_in_qual,
  (qual ILIKE '%auth.uid()%') AS binds_auth_uid,
  (with_check IS NULL) AS with_check_null,
  length(qual) AS qual_len
FROM pg_policies
WHERE schemaname = 'storage'
  AND policyname = 'mycar_backup_reader_select_objects';

-- Esperado: 1 fila, cmd=SELECT, both_buckets_in_qual=true, binds_auth_uid=true, with_check_null=true

-- 2) ¿Hay policies de escritura que apliquen a authenticated de forma amplia?
SELECT policyname, cmd, roles,
       left(qual, 120) AS qual_prefix,
       left(coalesce(with_check, ''), 120) AS with_check_prefix
FROM pg_policies
WHERE schemaname = 'storage'
  AND tablename = 'objects'
  AND cmd IN ('INSERT', 'UPDATE', 'DELETE', 'ALL')
ORDER BY cmd, policyname;

-- Revisar manualmente: ninguna debe ser USING/WITH CHECK true para authenticated
-- sin restricción de owner/path. Las de dueño (foldername = auth.uid) son OK para MYCAR
-- y NO otorgan write al usuario backup (uid distinto).
