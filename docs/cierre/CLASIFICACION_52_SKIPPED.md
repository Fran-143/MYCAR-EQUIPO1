# Clasificación de las 52 pruebas omitidas

Fuente: surefire tip integrado (suite amplia previa).

| Categoría | Suites | # | Cómo ejecutar | Estado |
|-----------|--------|---|---------------|--------|
| **Seguridad crítica — MFA** | `MfaAdminIntegrationTest` | 5 | Docker PG + `MYCAR_RF02_TEST_*` | PENDIENTE (Docker off) |
| **PostgreSQL — vehículos** | `RegistroVehiculoServicePostgresTest`, `ConsultaRegistroVehiculoPostgresTest` | 31 | `-Dmycar.rf08.tests=true` + `MYCAR_TEST_JDBC_*` (PG desechable, no Neon) | PENDIENTE |
| **PostgreSQL — mantenimiento** | `RegistroMantenimientoConcurrenciaTest`, `RegistroMantenimientoJdbcDaoTest` | 15 | JDBC desechable | PENDIENTE |
| **IT no crítica / opcional** | `AnularAlertaEa08LocalIT` | 1 | IT local alertas | PENDIENTE opcional |

**Fuera del 52** (gated por otros env): Registro/OTP/Auth → `scripts/test_rf02.py` (también Docker).

Compensación pre-deploy: **41 unitarios críticos PASS** (IDOR, outbox, probar*, fotos, SOAT auth, Supabase URL).
