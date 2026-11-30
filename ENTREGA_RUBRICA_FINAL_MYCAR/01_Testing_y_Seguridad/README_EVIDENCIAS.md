# 01 — Testing y Seguridad

## Evidencias existentes (referencias)
- `docs/cierre/VALIDACION_FINAL_1.0.29.md` — IDOR unitario, suite 108
- `docs/cierre/MATRIZ_PRUEBAS_1.0.29.md`
- `docs/cierre/INFORME_PREDEPLOY_1.0.29.md`
- `docs/ENTREGA_SOAT_SEGURIDAD_F1.md`
- `backend/src/test/java/**` (~118)
- `android/app/src/test/java/**` (~44)
- `scripts/idor_http_aislado.ps1` (procedimiento; ejecución HTTP PENDIENTE)

## Pendiente de generar (humano)
| Evidencia | Dónde | Qué mostrar | Criterio |
|---|---|---|---|
| Corrida Maven surefire | PC dev | Resumen tests PASS | C1 |
| Corrida Gradle test | PC dev | Android unit PASS | C1 |
| Informe taller Testing 60% | Curso/Drive | % con base definida + fecha | C1 |
| Informe taller Seguridad 70% | Curso/Drive | Observaciones levantadas/cerradas | C1 |
| Captura MFA admin | App | Challenge TOTP | C1 |
| Captura IDOR denegado | App/HTTP | 403 vehículo ajeno | C1 |

## Herramientas atribuidas (solo presentes)
JUnit, Spring Boot Test, MockMvc, H2, scripts PowerShell, ADB (ops). No afirmar herramientas no instaladas.
