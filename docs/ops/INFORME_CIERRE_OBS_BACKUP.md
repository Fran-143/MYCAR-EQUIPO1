# Informe breve — observabilidad + backups (pre-autorización prod)

## 1. Nuevo commit seguro
Ver tip de `ops/observabilidad-prod-segura` en origin tras push (base `7b406c3` + obs mínima).

## 2. Tests
- Unit/MockMvc observabilidad + auth 401/OK
- Pipeline cifrado desechable (sintético ≠ Neon)
- Health LIVE (prod sin cambios)

## 3. Workflow
`mycar-backup-neon.yml`: pg_dump real + age + artifact solo `.age` + evidencia; `if` compatible con schedule; schedule **comentado**.

## 4. Destino seguro
Artifact cifrado age, retención 7d. Clave privada offline. Preferible bucket privado cuando se autorice.

## 5. Costos / límites
Actions minutos free; sin servicio de pago. Schedule solo en rama default.

## 6. Activación pendiente
Secrets + 1 dispatch AUTORIZADO + (opcional) schedule en default branch. Confirmación SHA Render.

## 7. Rollback
Quitar profile observabilidad; redeploy SHA previo anotado.

## 8. Para 5/5 Monitoreo
Deploy observabilidad + capturas health + log JSON + resumen 401/200 + plan.

## 9. Para 5/5 Mantenimiento
1 corrida programada/dispatch exitosa cifrada + restore drill del dump real descifrado en desechable + capturas cron + manual.
