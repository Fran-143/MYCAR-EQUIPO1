# Release candidate — estado

**Veredicto actual:** **RELEASE CANDIDATA CON VALIDACIONES PENDIENTES**

| Ítem | Valor |
|------|-------|
| Rama | `cierre/mycar-release` |
| Commit seguridad | `b9b4876` |
| Base tip versionName | 1.0.27 (versionCode 99) — no retroceder |
| APK 1.0.8 publicada | Intacta (no sobrescrita) |
| Sandbox / prueba 14d / registro | **Conservados** |
| P0 abiertos | 0 |
| P1 código corregidos (esta rama) | Outbox fantasma, probar*, fotos fake mensaje, MFA gaps, backup |
| Pendiente físico | E2E Samsung, IDOR live, confirmación env Supabase |
| Pendiente humano | Política 1.1, publish Release, deploy |

No declarar **RELEASE VALIDADA** hasta E2E Samsung + IDOR + baseline APK↔backend desplegado con OK humano.
