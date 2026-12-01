# M3 cierre final — pre-autorización primer respaldo real

**Smoke MYCAR:** OK (fotos/documentos).  
**Sin** respaldo completo ejecutado · **Sin** Task Enable · **Sin** service_role · $0

---

## 1. Política RLS (condición completa)

Diseño aplicado (`mycar_backup_reader_select_objects`):

```text
FOR SELECT TO authenticated
USING (
  auth.uid() = '<backup-uuid>'::uuid
  AND bucket_id IN ('mycar-fotos-privadas', 'mycar-documentos-privados')
)
with_check NULL
```

Verificación SQL (solo lectura): `scripts/ops/supabase_m3_policy_verify.sql`  
Esperado: `both_buckets_in_qual=true`, `binds_auth_uid=true`, `cmd=SELECT`.

Evidencia operativa: list OK en **ambos** buckets (sonda + dry-run).

---

## 2. UPDATE / DELETE efectivos (ejecutado — no NoSuchKey)

Sonda: `probe_supabase_m3_mutations.ps1 -AllowExistingTarget` → **go=true**

| Bucket | UPDATE | DELETE | object_intact |
|---|---|---|---|
| documentos | AccessDenied / RLS | AccessDenied | true (size probe 45 B) |
| fotos | AccessDenied / RLS | AccessDenied | true (size probe ~42 KiB) |

INSERT (cierre anterior): `new row violates row-level security policy`.  
Smoke MYCAR: **OK**.

---

## 3. Inventario (evidencia conservada)

| Corrida | count | bytes | notas |
|---|---|---|---|
| Dry-run inicial M3 | **87** | (sin suma en log) | `downloaded=0`, evidencia operativa previa |
| Dry-run cierre `20261201_015322` | **88** | **87 932 446** bytes exactos | `unknown=0`; +1 objeto vs corrida previa (p.ej. smoke) |

Archivo: `C:\Proyectos\MyCarSecure\SupabaseStorage\registry\inventory_dry_run_20261201_015322.json`

Por bucket (cierre):

- fotos: 19 objs · 5 639 501 bytes  
- documentos: 69 objs · 82 292 945 bytes  

---

## 4. Presupuesto transferencia

| Límite | Capacidad | Usado meter | Inventario vs cupo |
|---|---|---|---|
| Run | 262 144 000 (250 MiB) | 0 | cabe: quedan **174 211 554** bytes de cupo de corrida |
| Mes 202612 | 1 073 741 824 (1 GiB) | 0 | cabe holgado |

≈ **83,863 MiB** de contenido a respaldar en el primer full (si no crece).

---

## 5. Vault + age

- Path `C:\Proyectos\MyCarSecure\SupabaseStorage`: **OK** (ACL usuario/SYSTEM/Administrators)
- `prep_supabase_restore_drill.ps1`: **age_roundtrip_lab=true**; weekly snapshots=0 (esperado pre-backup)
- Identity/recipient Supabase presentes (no Neon)

---

## 6. Comando primer respaldo completo (NO ejecutar hasta tu OK)

```powershell
cd C:\Proyectos\MyCarEquipo1-talleres-apk
$recip = (Get-Content -Raw "$env:USERPROFILE\MyCarSecure\mycar-supabase-storage-age.recipient.txt").Trim()
$ident = "$env:USERPROFILE\MyCarSecure\mycar-supabase-storage-age.key"
powershell -NoProfile -ExecutionPolicy Bypass `
  -File scripts\ops\sync_supabase_storage_backup.ps1 `
  -AllowReal `
  -AgeRecipient $recip `
  -AgeIdentity $ident `
  -ApplyAcl `
  -MaxRunBytes 262144000 `
  -MaxMonthBytes 1073741824
```

**Task Scheduler:** sigue Disabled.

---

## 7. Restore local (preparado)

```powershell
powershell -File scripts\ops\prep_supabase_restore_drill.ps1
```

Tras el primer snapshot: drill de `restore_object` sobre un `key_fp` del manifiesto.

---

## 8. Veredicto

**GO** para el primer respaldo real (full age), condicionado solo a que confirmes en SQL Editor (1 vez, sin pegar UUID aquí):

`both_buckets_in_qual = true` en `supabase_m3_policy_verify.sql`.

Si ese SELECT ya lo verificaste en M2 con ambos nombres de bucket → **GO pleno**.
