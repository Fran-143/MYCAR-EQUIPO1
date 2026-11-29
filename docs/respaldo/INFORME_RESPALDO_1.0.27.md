# Informe A–T — Respaldo y auditoría MyCar 1.0.27

Fecha: 2026-11-29  
Rama código: `respaldo/mycar-v1.0.27-validada`  
Tip docs: `9c16464` · Código versión: `d6a8ab8`

| # | Tema | Resultado |
|---|------|-----------|
| **A** | Ruta APK 1.0.27 original | **No disponible en disco.** Histórica: `…/android/app/build/outputs/apk/release/app-release.apk` (sobrescrita por 1.0.28). No hay `dist/release/MyCar-1.0.27*.apk`. |
| **B** | SHA-256 | Histórico auditado: `0538A90165D8C2BFDE353FBF58408449E6725CB2625F4FC41593A6528DD4635A`. Binario con ese hash: **no encontrado**. |
| **C** | Firma | Documentada en auditoría: `CN=MyCar Release, OU=MyCar, O=MyCar, L=Lima, ST=Lima, C=PE`. Cert SHA-256: `b71e6b47bfd91d741433287d5750ca75d2f5909317ceaf6d88b9717b574345fd` (misma cadena que 1.0.25/1.0.28 actuales). |
| **D** | Commit exacto | `d6a8ab83564e11753504515dccc8dd61165ff202` (`versionName` 1.0.27 / `versionCode` 99). |
| **E** | Rama de respaldo | `respaldo/mycar-v1.0.27-validada` (worktree `C:\Proyectos\MyCar-respaldo-v1027`). `cierre/mycar-release` **no alterada**. |
| **F** | Enlace GitHub rama | https://github.com/Fran-143/MYCAR-EQUIPO1/tree/respaldo/mycar-v1.0.27-validada |
| **G** | Estado subida | **OK** — branch + tag `v1.0.27` → `d6a8ab8` en origin. |
| **H** | GitHub Release draft | **Creado** (draft=true, id 462039451). Asset: `MyCar-1.0.27-AUDIT-SHA256.txt` (sin APK binaria). URL draft: ver releases del repo (aparece como untagged mientras draft). **v1.0.8 intacta** (draft=false, 2 assets). |
| **I** | Funciones conservadas | Congeladas en docs; sin desactivar registro/sandbox/planes/alertas/etc. |
| **J** | Registro de cuentas | **Operativo** en `d6a8ab8` (permitAll registro/OTP). |
| **K** | Sandbox académico | **enabled=true** en `application-render.properties`. |
| **L** | Prueba gratuita | **enabled**, `P14D`, max 1. |
| **M** | Diff 1.0.27 vs 1.0.28 | Solo hardenings `b9b4876` + bump 100 + docs; ver `COMPARATIVA_1.0.27_vs_1.0.28.md`. |
| **N** | Correcciones a incorporar | Outbox/eliminación, gate `/probar*`, fake fotos, MFA admin, allowBackup/FCM — **selectivas**, sin cambiar reglas. |
| **O** | Pruebas regresión | OutboxVigencia*, ProbarGate*, eliminación RF65, registro, sandbox/prueba 14d, push real, E2E Samsung. |
| **P** | Backend compatible | Tip 1.0.27 alineado con ops keep-alive `d6a8ab8`; deploy Render puede estar adelante — fijar trío al integrar. |
| **Q** | Pendientes | Recuperar APK desde Samsung; E2E; IDOR; port selectivo seguridad; versionCode ≥101 para siguiente binario. |
| **R** | Riesgos abiertos | S1–S7 en `AUDITORIA_1.0.27.md` (outbox, probar*, fake, MFA, backup, IDOR, gobernanza). |
| **S** | Documentación | `docs/respaldo/*` en la rama de respaldo. |
| **T** | Próximos pasos | 1) Conectar Samsung y extraer APK vc99 si aún instalada. 2) Adjuntar APK real al draft tras verificar SHA. 3) Rama hardening desde `d6a8ab8` con cherry-pick de `b9b4876`. 4) Tests + E2E. 5) Publicar solo con OK humano (sin tocar v1.0.8). |

**Nota de honestidad:** no se recompiló ni se presentó un APK nuevo como el binario probado. Samsung no estaba conectado.
