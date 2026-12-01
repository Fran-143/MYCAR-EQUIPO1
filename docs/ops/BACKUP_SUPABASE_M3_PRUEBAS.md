# FASE M3 — Verificación de aislamiento y permisos (A′)

**Objetivo:** demostrar que el usuario backup solo puede **listar/descargar** en los dos buckets autorizados, y que **no** puede subir ni borrar.  
**Sin** `service_role` / `sb_secret_` en el PC. **Sin** Enable de Task Scheduler. **Sin** respaldo completo. Solo objetos sintéticos bajo `m3-isolation-probe/`.

Costo $0 (Auth + Storage Free).

---

## 1. Verificación de política M2 (buckets)

La policy `mycar_backup_reader_select_objects` **debe** limitar `SELECT` a:

- `mycar-fotos-privadas`
- `mycar-documentos-privados`

### Comprobación en SQL Editor (solo lectura)

```sql
SELECT policyname, tablename, cmd, roles, qual, with_check
FROM pg_policies
WHERE schemaname = 'storage' AND policyname = 'mycar_backup_reader_select_objects';
```

**GO local de policy si `qual` contiene:**

1. `auth.uid() = '<UUID-backup>'::uuid`
2. ambos nombres de bucket (o `bucket_id IN (…)`)
3. `cmd = SELECT`, `roles` incluye `authenticated`, `with_check` NULL

**NO-GO de policy si** `qual` solo amarra el UUID **sin** filtrar los dos buckets (acceso SELECT demasiado amplio en `storage.objects`).

Si falta el filtro de buckets: no continuar M3 en vivo; corregir con el SQL de `scripts/ops/supabase_m2_backup_select_policies.sql` (DROP + CREATE con UUID real) **solo** si lo autorizas.

Opcional al lanzar la sonda:

```powershell
# Pega el texto de `qual` solo en tu terminal local (no en el chat):
powershell -File scripts/ops/probe_supabase_m3_isolation.ps1 -PolicyQual '<pega-qual-aqui>'
```

---

## 2. Credenciales — pasos manuales (sin pegar secretos en el chat)

Hazlo **solo en tu PC**, en una ventana PowerShell local. No copies URL/tokens/passwords a Cursor ni a PRs.

### A. Material que necesitas (fuera del chat)

| Dato | Dónde está |
|---|---|
| Project URL `https://….supabase.co` | Dashboard → Project Settings |
| Publishable / anon key | API Keys (**no** secret / service_role) |
| Email + password del usuario backup (M1) | Tu gestor de contraseñas |
| UUID del usuario backup | Authentication → Users |

### B. Guardar en Windows Credential Manager (recomendado)

Desde la raíz del repo:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/store_supabase_backup_credential.ps1 -BootstrapFromPassword
```

El script pedirá (entrada oculta donde aplica):

1. Project URL  
2. Publishable key  
3. Email del backup  
4. Password del backup  

Internamente hace password-grant, guarda **solo** en Credential Manager:

- Target: `MyCar/SupabaseStorageBackup`
- UserName: project URL  
- Blob JSON: `{kind:auth_user, publishable, refresh_token, user_id}`

**No** imprime el `access_token` completo en archivos del repo.  
**No** uses `sb_secret_`.

Alternativa sin password en el script: obtén `refresh_token` tú (cliente Auth / una sola llamada local) y ejecuta el store **sin** `-BootstrapFromPassword`; pegarás el refresh solo en el prompt oculto.

### C. Verificar que quedó guardado

Panel Windows → Credential Manager → Windows Credentials → Generic Credentials → `MyCar/SupabaseStorageBackup`.  
No abras el blob en el chat.

### D. Quitar credencial

```powershell
powershell -File scripts/ops/store_supabase_backup_credential.ps1 -Remove
```

---

## 3. Motor A′ (ya en código)

| Pieza | Rol |
|---|---|
| `AuthUserReadOnlyClient` | list/download con publishable + JWT usuario |
| `--auth-mode auth_user` | default; `elevated_secret` **rechazado** |
| `sync_supabase_storage_backup.ps1` | CredRead → refresh → rota blob en Cred Manager → env efímero → limpia env |
| `supabase_backup_auth_user_refresh.py` | `grant_type=refresh_token` |
| Probes | `m3_supabase_isolation_probe.py` + `probe_supabase_m3_isolation.ps1` |

Renovación: si Auth rota `refresh_token`, el wrapper **reescribe** el blob en Credential Manager (persistencia local segura; sin disco vault / sin git).

---

## 4. Pruebas M3 en vivo (tras Cred Manager)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/ops/probe_supabase_m3_isolation.ps1
```

| ID | Esperado |
|---|---|
| P1 List fotos | HTTP 200 |
| P2 List documentos | HTTP 200 |
| P5 Upload sintético `m3-isolation-probe/…` | denegado (401/403/…) |
| P6 Delete sintético | denegado |
| P7 MYCAR app | intacta (smoke manual: subir/ver foto o doc como siempre) |

La sonda **no** usa keys de usuarios reales. Si un upload sintético colara (200), intenta cleanup DELETE del mismo key sintético.

**No** ejecutes aún:

- `sync_supabase_storage_backup.ps1 -AllowReal` sin dry-run autorizado  
- Enable de Task Scheduler  
- respaldo completo

---

## 5. Pruebas sintéticas + CI (sin red / sin prod)

```powershell
py -3 scripts/ops/test_supabase_storage_backup.py -v
py -3 scripts/ops/test_supabase_backup_auth_user_m0.py -v
```

Workflow: `.github/workflows/mycar-supabase-storage-backup.yml` (incluye auth_user + refusals).

---

## 6. Criterio GO / NO-GO

| Veredicto | Condición |
|---|---|
| **GO M3** | Policy con UUID **y** ambos buckets; Cred Manager auth_user; sonda list OK ambos buckets; upload/delete denegados; tests sintéticos OK; MYCAR smoke OK |
| **GO CONDICIONAL** | Sintéticos + CI OK y policy OK en SQL, pero sonda en vivo pendiente de que configures Cred Manager |
| **NO-GO** | Policy sin filtro de buckets; escritura permitida al backup user; app MYCAR rota; uso de service_role en PC |

---

## 7. Qué reportar (sin secretos)

Mensaje tipo: **“M3 OK: list ambos buckets, upload/delete denegados, app intacta, Cred Manager auth_user”**  
Sin tokens, passwords ni object keys de usuarios.
