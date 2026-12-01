-- =============================================================================
-- MyCar M0 — AUDITORÍA SOLO LECTURA (Supabase SQL Editor)
-- =============================================================================
-- Autorizado: FASE M0. PROHIBIDO: CREATE/ALTER/DROP/INSERT/UPDATE/DELETE/TRUNCATE.
-- Pegar cada bloque en el SQL Editor y exportar resultados (CSV/JSON) de forma
-- privada. No pegues secretos ni object keys de usuarios en Issues/PRs.
-- =============================================================================

-- A) Buckets relevantes (metadatos; sin listar objetos)
SELECT id, name, public, file_size_limit, allowed_mime_types, created_at
FROM storage.buckets
WHERE name IN ('mycar-fotos-privadas', 'mycar-documentos-privados')
   OR name ILIKE '%mycar%'
ORDER BY name;

-- B) Todas las policies en schema storage
SELECT
  schemaname,
  tablename,
  policyname,
  permissive,          -- PERMISSIVE vs RESTRICTIVE
  roles,
  cmd,                 -- SELECT/INSERT/UPDATE/DELETE/ALL
  qual AS using_expr,
  with_check
FROM pg_policies
WHERE schemaname = 'storage'
ORDER BY tablename, cmd, policyname;

-- C) Policies de storage.objects que afectan authenticated / anon / public
SELECT policyname, permissive, roles, cmd, qual, with_check
FROM pg_policies
WHERE schemaname = 'storage'
  AND tablename = 'objects'
  AND (
    roles::text ILIKE '%authenticated%'
    OR roles::text ILIKE '%anon%'
    OR roles::text ILIKE '%public%'
    OR roles::text = '{public}'
  )
ORDER BY cmd, policyname;

-- D) Policies de storage.buckets (mismo filtro de roles)
SELECT policyname, permissive, roles, cmd, qual, with_check
FROM pg_policies
WHERE schemaname = 'storage'
  AND tablename = 'buckets'
  AND (
    roles::text ILIKE '%authenticated%'
    OR roles::text ILIKE '%anon%'
    OR roles::text ILIKE '%public%'
    OR roles::text = '{public}'
  )
ORDER BY cmd, policyname;

-- E) Policies PELIGROSAS para un futuro usuario backup (authenticated)
--    Cualquier SELECT/ALL con USING (true) o muy amplio otorga lectura extra.
SELECT
  n.nspname AS schema,
  c.relname AS relation,
  p.polname AS policy,
  CASE p.polcmd
    WHEN 'r' THEN 'SELECT'
    WHEN 'a' THEN 'INSERT'
    WHEN 'w' THEN 'UPDATE'
    WHEN 'd' THEN 'DELETE'
    WHEN '*' THEN 'ALL'
    ELSE p.polcmd::text
  END AS cmd,
  pg_get_expr(p.polqual, p.polrelid) AS using_expr,
  pg_get_expr(p.polwithcheck, p.polrelid) AS with_check,
  ARRAY(
    SELECT pr.rolname FROM pg_authid pr WHERE pr.oid = ANY (p.polroles)
  ) AS roles
FROM pg_policy p
JOIN pg_class c ON c.oid = p.polrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE p.polpermissive = true
  AND (
    pg_get_expr(p.polqual, p.polrelid) ILIKE '%true%'
    OR pg_get_expr(p.polqual, p.polrelid) IS NULL
    OR pg_get_expr(p.polqual, p.polrelid) ILIKE '%auth.role()%'
  )
  AND n.nspname NOT IN ('pg_catalog', 'information_schema')
ORDER BY n.nspname, c.relname, p.polname;

-- F) Grants a anon / authenticated / PUBLIC en schemas expuestos (tablas/vistas)
SELECT
  table_schema,
  table_name,
  privilege_type,
  grantee
FROM information_schema.table_privileges
WHERE grantee IN ('anon', 'authenticated', 'PUBLIC')
  AND table_schema NOT IN ('pg_catalog', 'information_schema')
ORDER BY table_schema, table_name, grantee, privilege_type;

-- G) Funciones ejecutables por anon / authenticated / PUBLIC
SELECT
  n.nspname AS schema,
  p.proname AS function,
  pg_get_function_identity_arguments(p.oid) AS args,
  r.rolname AS grantee,
  has_function_privilege(r.oid, p.oid, 'EXECUTE') AS can_execute
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
CROSS JOIN (SELECT oid, rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated', 'PUBLIC')) r
WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')
  AND has_function_privilege(r.oid, p.oid, 'EXECUTE')
ORDER BY n.nspname, p.proname, r.rolname;

-- H) RLS habilitado por tabla (schemas app + storage)
SELECT
  n.nspname AS schema,
  c.relname AS table_name,
  c.relrowsecurity AS rls_enabled,
  c.relforcerowsecurity AS rls_forced
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind = 'r'
  AND n.nspname IN ('storage', 'public', 'auth', 'extensions')
ORDER BY n.nspname, c.relname;

-- I) Resumen: ¿existen policies INSERT/UPDATE/DELETE/ALL en storage.objects
--    para authenticated que el backup user heredaría?
SELECT policyname, cmd, roles, qual, with_check
FROM pg_policies
WHERE schemaname = 'storage'
  AND tablename = 'objects'
  AND cmd IN ('INSERT', 'UPDATE', 'DELETE', 'ALL')
  AND (
    roles::text ILIKE '%authenticated%'
    OR roles::text ILIKE '%public%'
  );

-- J) Confirmación de nombres de policy reservados (no deben existir aún)
SELECT policyname, tablename, cmd
FROM pg_policies
WHERE schemaname = 'storage'
  AND policyname ILIKE 'mycar_backup%';
