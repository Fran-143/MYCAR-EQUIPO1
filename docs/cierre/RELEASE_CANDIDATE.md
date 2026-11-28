# Release candidate — estado

**Veredicto actual:** **RELEASE CANDIDATA CON VALIDACIONES PENDIENTES**

| Ítem | Valor |
|------|-------|
| Rama | `cierre/mycar-release` |
| Commit seguridad | `b9b4876` |
| Commit versión candidata | `6311990` |
| versionName / versionCode | **1.0.28 / 100** |
| APK candidata | `android/app/build/outputs/apk/release/app-release.apk` |
| Copia evidencia | `evidencias/cierre/app-release-1.0.28-vc100.apk` (gitignored `*.apk`) |
| SHA-256 | `F3DB311EFDA2F5FB489DDB09A0DC8C7BC6611DE7966287E5E8868B48422CBA85` |
| APK 1.0.8 publicada | Intacta (no sobrescrita) |
| Sandbox / prueba 14d / registro | **Conservados** |
| P0 abiertos | 0 |
| P1 código corregidos (esta rama) | Outbox fantasma, probar*, fotos fake mensaje, MFA gaps, backup |
| Pendiente físico | E2E Samsung, IDOR live, confirmación env Supabase |
| Pendiente humano | Política 1.1, publish Release, deploy |

No declarar **RELEASE VALIDADA** hasta E2E Samsung + IDOR + baseline APK↔backend desplegado con OK humano.

Detalle: `docs/cierre/INFORME_CIERRE_FINAL.md`
