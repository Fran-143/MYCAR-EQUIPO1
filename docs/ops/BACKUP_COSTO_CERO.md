# Política de infraestructura costo $0 — MyCar

**Decisión (2026-11-30):** no registrar tarjetas bancarias ni contratar servicios con cobros automáticos por exceso de límites.  
Cloudflare R2 para backups queda **cancelado / permanentemente desactivado** hasta nueva autorización explícita.

## Estado del sistema de backups

| Componente | Estado | Costo |
|---|---|---|
| Neon `pg_dump` semanal + age | **Activo** (cron `17 6 * * 0`) | $0 en plan free (lectura) |
| Artifact GitHub 35d | **Activo** | $0 en repo público (Actions compute) |
| Watchdog schedule | **Activo** | $0 (repo público) |
| Código vault R2 4+1 (PR #64/#65) | **Conservado, OFF** (`MYCAR_BACKUP_R2_ENABLED` ≠ true) | $0 mientras off |
| Vault local 4+1 | **Implementado** en `C:\Proyectos\MyCarSecure` (fuera de Git) + Task Scheduler opcional | $0 (disco local) |
| Activación R2 / buckets / billing CF | **Cancelada** | N/A |

## Límites free (orientativos — verificar en cada dashboard)

Valores sujetos a cambio por el proveedor. Fuentes consultadas nov/2026.

### GitHub (repo público MyCar)

| Recurso | Free típico | Riesgo de cobro |
|---|---|---|
| Actions runners (repo **público**) | Ilimitado en runners estándar | Bajo si el repo sigue público |
| Artifact storage (cuenta Free) | ~500 MB compartido artifacts+Packages | Con tarjeta: posible cobro; **sin tarjeta**: límites/suspensión según política GH |
| Compute privado | Allowance ~$12/mes (privados) | Solo aplica a repos privados |

**Preventivo:** mantener `Fran-143/MYCAR-EQUIPO1` **público**; no añadir payment method a la org/cuenta “por si acaso”; retention artifacts 35d ya acotada; sync local reduce dependencia del storage GH.

### Neon (Postgres)

| Recurso | Free | Al exceder (sin upgrade) |
|---|---|---|
| Storage | ~1 GB/proyecto (tope cuenta ~20 GB) | Operaciones de escritura que crecen fallan; **no** cobra overage en Free |
| Compute | ~100 CU-h/proyecto/mes | Compute suspendido hasta el mes siguiente |
| Egress | ~5 GB/proyecto/mes | Límite; sin cobro automático en Free |

**Preventivo:** no pasar a Launch/Scale; vigilar tamaño DB y CU-hours; scale-to-zero ya ayuda.

### Supabase (Storage fotos/docs)

| Recurso | Free | Al exceder |
|---|---|---|
| DB | ~500 MB/proyecto | Restricciones / grace (Free no factura overage) |
| File storage | ~1 GB | Grace / aviso; Free no cobra overage |
| Egress | ~5 GB + 5 GB cached | Igual |
| Proyectos | 2 activos; pausa tras ~1 semana inactividad | Pausado ≠ cobro |

**Preventivo:** no upgrade a Pro sin OK; no desactivar spend cap en planes de pago; plan de backup de blobs sigue aparte y **no** implementado (evitar storage cloud de pago).

### Render (backend)

| Recurso | Free | Con tarjeta vs sin tarjeta |
|---|---|---|
| Web service | 750 h/mes; spin-down 15 min idle | Sin tarjeta: exceso de bandwidth/pipeline → **suspende**, no cobra |
| Bandwidth / pipeline | Incluidos en workspace | **Con tarjeta:** puede facturar suplementos |

**Preventivo crítico:** **no añadir payment method** en Render si la política es $0 estricto; monitorear “Monthly Included Usage”.

### Cloudflare (Workers / DNS / R2)

| Recurso | Free | Cobro |
|---|---|---|
| Workers Free | ~100k req/día, CPU corto | Exceso → fallos; Workers Paid = suscripción |
| R2 | Free tier 10 GB / ops, **pero** activar R2 suele exigir **método de pago** | Riesgo de factura $0.00 con línea R2 + cobro si se supera |

**Preventivo:** **no activar suscripción R2**; no añadir tarjeta “solo para R2”; Workers existentes: permanecer en Free; no tocar crons/Workers de alertas en esta iniciativa.

## Servicios que pueden generar cobros automáticos

1. **Cualquier plataforma con tarjeta registrada** + overages (Render bandwidth, GH privado, CF R2/Workers Paid, Supabase Pro sin spend cap).
2. **Activar R2** (requiere billing profile aunque el uso quepa en free).
3. **Upgrades** Neon Launch/Scale, Supabase Pro, Render paid compute, Cloudflare Workers Paid.

## Medidas preventivas (checklist personal)

- [ ] No registrar tarjetas en Neon / Supabase / Render / Cloudflare / GitHub para MyCar.
- [ ] Confirmar que **no** existen secrets `MYCAR_BACKUP_R2_ENABLED`, `R2_*` activos (o ENABLED ≠ true).
- [ ] No crear buckets R2.
- [ ] Tras cada domingo: `sync_local_backup_vault.ps1` (o Task Scheduler local).
- [ ] Revisar mensualmente dashboards de usage (Neon storage, Supabase storage/egress, Render bandwidth, CF Workers).
- [ ] Mantener restore drill ocasional desde vault **local** (no prod).
- [ ] No implementar aún backup cloud de Supabase Storage sin plan $0 revisado.

## Rollback R2 (si alguna vez se activó por error)

1. Borrar o poner `MYCAR_BACKUP_R2_ENABLED` ≠ `true`.
2. Opcional: borrar secrets `R2_*` y `MYCAR_BACKUP_R2_DRY_RUN`.
3. El cron Neon + artifact + watchdog siguen sin cambios.
