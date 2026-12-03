# Reporte — Despliegue MYCAR (cierre definitivo)

**Fecha:** 2026-12-01  
**Deploy:** manual Render commit `53f5ce12` (tree = merge PR #74)

---

## 1. Estado LIVE (evidencia)

| Ítem | Valor |
|------|-------|
| GitHub Deployment | id `8190426804` · sha `53f5ce12e003…` · created `2026-12-01T08:37:05Z` |
| Status | **`success`** (`2026-12-01T08:40:32Z`) |
| Marcador runtime | header `X-Correlation-Id` presente (código #74; ausente en tip previo `512cfeb0`) |
| Health | `UP` — liveness + readiness HTTP 200 |
| URL | https://mycar-backend-1dxi.onrender.com/ |
| Rollback tip | `512cfeb02324ceb89402ff5523593d1a2b2b0d66` |
| Merge #74 | `9203762681608e354614a14c3eed56aeb468811e` |
| Tree | `f90d91a6ff466ff53aa85022e8cdb8895310f125` (idéntico) |

## 2. Neon / migraciones / Supabase

| Check | Resultado |
|-------|-----------|
| Flyway pre-deploy | v55 / pending=0; prod `SPRING_FLYWAY_ENABLED=false` |
| Arranque Live | OK — perfil render con `initialization-fail-timeout=20s` (fallaría si Neon inaccesible al boot) |
| Health DB indicator | Desactivado a propósito (`management.health.db.enabled=false`) — no usar health como prueba SQL |
| Consulta SQL directa desde este entorno | No disponible (sin JDBC en vault local / sin psql) |
| Supabase | Rutas documentos auth-gated vivas (403); Storage end-to-end → celular |

## 3. Memoria plan Free (512 MB)

Mitigaciones ya en `application-render.properties` (sin cambio en este cierre):

- Hikari `maximum-pool-size=3`, `minimum-idle=0`
- Health sin DB probe (evita cold-start Neon tumbar puerto)
- Sin metadata JDBC Hibernate al boot
- Mail SMTP auto-config excluido

Métricas JVM **no expuestas** (`actuator` solo `health`). En smoke post-LIVE: sin timeouts/5xx masivos. **No** se afirma heap numérico en vivo.

## 4. Smoke no destructivo (post-LIVE)

Evidencia: `docs/auditoria/_cierre_smoke_final.json`, `_cierre_live_probe.json`

- Auth login inválido → 400, sin fuga de secretos
- Módulos (vehículos, km, mantenimientos, alertas, documentos, notificaciones, push, preferencias) → 401/403 + `X-Correlation-Id`
- Cron interno sin secreto → **401** (no ejecución indebida)
- Worker CF: `EVAL COMPLETO`; crons documentados; **no** se invocó `/run` ni `/run-push`

## 5. APK

Ver informe definitivo — hash y firma OK.
