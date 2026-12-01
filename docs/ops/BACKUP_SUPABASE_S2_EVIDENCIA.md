# Evidencia pruebas sintéticas — Supabase Storage S2

Fecha: 2026-11-30 (hora operador)  
Comando:

```text
py -3 scripts/ops/test_supabase_storage_backup.py -v
```

Resultado: **Ran 21 tests … OK** (exit 0)

| # | Caso | Resultado |
|---|---|---|
| 01 | Backup inicial completo | OK |
| 02 | Incremental sin re-descarga | OK |
| 03 | Objeto modificado | OK |
| 04 | Eliminado → tombstone + blob retenido | OK |
| 05 | Deduplicación mismo contenido | OK |
| 06 | Paginación | OK |
| 07 | Interrupción / reanudación | OK |
| 08 | Cifrado y restauración lab | OK |
| 09 | Límite transferencia / pausa | OK |
| 10 | Fallos cuentan egress | OK |
| 11 | Retención 4+1 | OK |
| 12 | Dry-run sin download/delete | OK |
| 13 | Fallo autenticación | OK |
| 14 | Integridad SHA-256 / cuarentena | OK |
| 15 | Cliente bloquea write/upload/delete | OK |
| 16 | Redacción de secretos | OK |
| 17 | CLI refuse sin --allow-real | OK |
| 18 | Snapshot incompleto no publicado | OK |
| 19 | Metadatos incompletos → re-download | OK |
| 20 | Mutex anti-concurrente | OK |
| 21 | Registry sin keys/nombres sensibles | OK |

Sin red, sin buckets reales, sin secretos de producción.
