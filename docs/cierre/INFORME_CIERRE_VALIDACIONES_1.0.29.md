# Informe A–J — Cierre validaciones pre-deploy 1.0.29

## A. Pruebas críticas ejecutadas

| Suite | Resultado |
|-------|-----------|
| Vehículos PG (`Registro*` + `Consulta*`) | **31 PASS** |
| Mantenimientos PG (JdbcDao + Concurrencia) | **15 PASS** |
| IDOR A≠B | **11 PASS** |
| MFA admin IT | **5/5 PASS** (fix test anti-reuso TOTP) |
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

Modos supabase + buckets **existen y son PRIVATE** — **verificados en Dashboard** por el propietario  
(`mycar-fotos-privadas` 5 MB; `mycar-documentos-privados` 10 MB).  
Persistencia E2E: **sigue pendiente** (post-deploy).

## D. Rama / commit

`integracion/hardening-p1-sobre-render-free` @ **`7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`**.  
Rollback: **`48c65fadc016736d882fb770648510d0f19d11cf`**.

## E. Procedimiento

Manual Deploy de la rama de integración · no force-push · no reemplazar destructivamente `deploy/render-free` · ver `DEPLOY_DEFINITIVO_PREPARADO_1.0.29.md`.

## F. Rollback

Redeploy **`48c65fadc016736d882fb770648510d0f19d11cf`**.

## G. Compatibilidad Android

1.0.29 **sí** · 1.0.27 **sí** · 1.0.8 core OK · sin APK/Release nuevas.

## H. Funcionalidades

Conservadas (incl. OTP/verificación, sandbox, P14D, push reales, keepalive). Hardening no tocó registro vs prod.

## I. Riesgos

Persistencia E2E fotos/docs (post-deploy; buckets PRIVATE ya verificados) · cold start Free.

## J. Veredicto

# **GO**

Buckets Dashboard verificados. Listo para **tu** autorización explícita de deploy. **No desplegado.**
