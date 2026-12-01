# Evidencia pruebas — Supabase Storage S2 (hardening auditoría PR #69)

Comando:

```text
py -3 scripts/ops/test_supabase_storage_backup.py -v
```

Resultado: **Ran 38 tests … OK** (incluye `AgeLabTests` + chunked download / headers)

| Área | Casos | Resultado |
|---|---|---|
| Core S2 (01–21) | full, incremental, tombstone, dedup, paginación, resume, restore, egress, 4+1, dry-run, auth, SHA, allowlist, redact, refuse, incomplete, mutex, registry | OK |
| Inventario recursivo (22–24, 32) | keys anidadas, list fail sin tombstones, HTTP simulado nested, folder vs file | OK |
| Retención fail-closed (25–27) | manifiesto corrupto, blob corrupto, clave crypto incorrecta | OK |
| Seguridad URL (28–29) | HTTPS only, host allow, redirect block | OK |
| Egress endurecido (30–31) | size mentiroso, persistencia meter | OK |
| Age lab | roundtrip cifrado/restore con claves temporales | OK |
| Chunked / headers (33–37) | budget mid-stream, parcial real, cargo desconocido, sb_secret vs JWT, Content-Length | OK |

CI workflow: `mycar-supabase-storage-backup.yml` (sin secretos prod).

Task Scheduler: permanece **Enabled=false**.
