# Informe A–J — Cierre validaciones pre-deploy 1.0.29

## A. Pruebas críticas ejecutadas

| Suite | Resultado |
|-------|-----------|
| Vehículos PG (`Registro*` + `Consulta*`) | **31 PASS** |
| Mantenimientos PG (JdbcDao + Concurrencia) | **15 PASS** |
| IDOR A≠B | **11 PASS** |
| MFA admin IT | **4 PASS / 1 FAIL** (`ea04a12` verificar TOTP 401) |
| Seguridad unitaria previa (outbox, probar*, fotos) | PASS |
| Docker Desktop | Arrancado y usable |

## B. Todavía no PASS / omitidas o drift

| Ítem | Nota |
|------|------|
| RF02 script registro directo | FAIL: endpoint `/registro` = **410 OTP** (diseño prod; tests viejos) |
| MFA `ea04a12` | 1 fallo; no se cambió MFA para forzar PASS |
| `MvpDatabaseTest` count 25 | Obsoleto (hay ~52–53 migraciones MVP); no bloquea deploy Render (Flyway off) |
| `AnularAlertaEa08LocalIT` | Opcional, no reejecutada |
| Persistencia Supabase E2E | Post-deploy |

## C. Buckets Supabase

Código/blueprint: `mycar-fotos-privadas`, `mycar-documentos-privados`.  
Modos: **confirmados supabase**.  
Private/existencia Dashboard Storage: **PENDIENTE humano**.

## D. Rama / commit

`integracion/hardening-p1-sobre-render-free` · tip con docs de cierre (código = `19a5a02`).  
Desplegar tip de esa rama (p. ej. `795cb05` o tip docs posterior).

## E. Procedimiento

Manual Deploy de la rama de integración · no force-push · no reemplazar destructivamente `deploy/render-free` · ver `DEPLOY_DEFINITIVO_PREPARADO_1.0.29.md`.

## F. Rollback

Redeploy **`48c65fa`**.

## G. Compatibilidad Android

1.0.29 **sí** · 1.0.27 **sí** · 1.0.8 core OK · sin APK/Release nuevas.

## H. Funcionalidades

Conservadas (incl. OTP/verificación, sandbox, P14D, push reales, keepalive). Hardening no tocó registro vs prod.

## I. Riesgos

Buckets Private sin ver · persistencia E2E · 1 fallo MFA IT · cold start Free.

## J. Veredicto

# **GO**

Listo para **tu** autorización explícita de deploy. **No desplegado.**
