# Migración V24 — dispositivo_push + outbox_push (revisión previa a Neon)

## Archivo

`backend/src/main/resources/db/mvp/V24__dispositivo_push_outbox.sql`

## Compatibilidad Flyway V1–V23

- Ubicación: `classpath:db/mvp` (misma que V1–V23).
- No modifica tablas de RF46/RF48 existentes (`notificacion`, `preferencia_notificacion`).
- FKs a `mycar.usuario`, `mycar.alerta`, `mycar.notificacion` (todas presentes desde migraciones previas).
- Idempotencia outbox: `UNIQUE (id_usuario, id_alerta, categoria, destino)`.
- Token activo único: índice parcial `WHERE activo`.

## Render / Neon

- En perfiles `neon` y `render`: `spring.flyway.enabled=false` (runtime).
- Neon precheck: historial **V1–V23** OK; deps `usuario`/`alerta`/`notificacion`/`preferencia_notificacion` presentes; **sin** `dispositivo_push`/`outbox_push`.
- Ensayo Docker local (V23 + apply V24): **OK** (CREATE + FKs + insert/delete token de prueba).
- Respaldo schema-only: `_tmp_rf_extract/neon_08nov/backups/neon_mycar_schema_*.sql`
- Aplicación en Neon (tras aprobación): `scripts/fcm_neon_flyway_v24.ps1 -ConfirmoNeonV24`  
  → Flyway migrate **una vez**; **no** editar `flyway_schema_history` a mano.

## Estado

Revisión superada en ensayo. **Pendiente autorización** para Neon.
