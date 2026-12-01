# Reporte único — Pruebas de software MYCAR

**Fecha:** 2026-12-01 (America/Lima)  
**Rama:** `cierre/rubrica-estandar-esperado`  
**Base commit referencia:** `e46cfaa` (working tree con correcciones posteriores)  
**Evidencia cruda:** `docs/auditoria/_backend_test_run.txt`, `docs/auditoria/_android_test_run.txt`  
**Integración PG (opcional):** `docs/auditoria/_backend_pg_integration_run.txt`, `docs/auditoria/_pg_test_dbs.txt`

---

## 1. Resumen comparativo

| Plataforma | Momento | Comando | Ejecutados | Fallos | Errores | Omitidos | Resultado |
|------------|---------|---------|------------|--------|---------|----------|-----------|
| Backend | Antes (auditoría inicial) | `mvn test` (suite amplia) | 714 | 6 | 8 | 73 | BUILD FAILURE |
| Backend | **Después (cierre, sin flags PG)** | `mvn test` | **870** | **0** | **0** | **219** | **exit 0** |
| Backend | **Después (PG aislado Docker)** | `scripts/ops/run_integration_tests_isolated.ps1` | **881** | **0** | **0** | **0** | **exit 0** |
| Android unit | Antes | `gradlew :app:testDebugUnitTest` | 353 | 12 | 0 | 0 | BUILD FAILURE |
| Android unit | **Después** | `gradlew :app:testDebugUnitTest` | **353** | **0** | **0** | **0** | **exit 0** |

Con PostgreSQL local aislado (no Neon) y flags IT, la suite ejecuta las IT previamente omitidas: **881/0/0/0**. Evidencia: `_backend_pg_integration.txt`.

---

## 2. Backend — ejecución posterior

- **Comando:** `cd backend && mvn test`
- **Surefire:** tests=870, failures=0, errors=0, skipped=219
- **Informes:** `backend/target/surefire-reports/`

### 2.1 Por qué 219 omitidos (no son fallos ocultos)

Cada skip está condicionado por diseño. Inventario por tipo de gate: `JUSTIFICACION_TESTS_OMITIDOS.md`.

Resumen:

| Mecanismo | Propósito |
|-----------|-----------|
| `@EnabledIf("backend.testsupport.LocalPostgresGate#available")` | IT Spring contra PG en `127.0.0.1:5432` |
| `@EnabledIfEnvironmentVariable` (`MYCAR_RF01_TEST_URL`, `MYCAR_RF02_TEST_URL`, `MYCAR_RF06_TEST_URL`, `MYCAR_V26_JDBC_URL`, `MYCAR_V27_JDBC_URL`, …) | BD desechable por RF |
| `@EnabledIfSystemProperty` (`mycar.db.tests`, `mycar.rf08.tests`, `mycar.rf18.tests`, `mycar.rf21.tests`, `mycar.rf34.tests`, `mycar.catalogo.tests`, …) | Flyway + JDBC bajo flag explícito |

**Conclusión:** Los 651 tests ejecutados en cierre **pasaron**. Los 219 omitidos requieren PostgreSQL local/CI o flags documentados.

### 2.2 PostgreSQL local vs Neon

- **Contenedor típico de desarrollo:** `mycarequipo1-postgres-1` (Docker Compose local en puerto 5432 — **no** es Neon prod).  
- **Regla de seguridad de datos:** `MvpDatabaseTest` y suites RF solo aceptan URLs `jdbc:postgresql://…/mycar_mvp_test_*` (bases **desechables**).  
- **Neon:** no se usa como target de tests en cierre; ver `REPORTE_DESPLIEGUE.md` para prod.

### 2.3 `MvpDatabaseTest` y crecimiento de migraciones

Clase: `backend/src/test/java/backend/db/MvpDatabaseTest.java`, activa con `-Dmycar.db.tests=true` y `MYCAR_TEST_JDBC_URL` apuntando a `mycar_mvp_test_*`.

- Tras `Flyway.migrate()`, la aserción fue **actualizada** de conteo fijo histórico a `aplicadas >= 25` porque el esquema MVP sigue creciendo (V1 + V2…Vn).  
- Sigue validando `flyway.validate()` y reglas de no tocar `mycar_mvp` real.

### 2.4 Correcciones que cerraron fallos previos

| Área | Antes | Corrección |
|------|-------|------------|
| Login / restricción activa | `LoginFlowTest` (3 FAIL) | Alineación con flujo de restricción activa |
| Push outbox | `OutboxPushServiceTest` (2 FAIL) | Stub de vigencia corregido |
| SOAT | `ValidadorSoatTest` (PatternSyntaxException) | Escape de regex en catálogo aseguradora |
| Cuentas / context | ApplicationContext errors en suite cuentas | Recursión `AseguradoraCatalogoService.perfil` + estabilización |
| RF46/47 | Endpoint ausente | `POST /api/v1/notificaciones/leer-todas` + tests (`leerTodasOk`) |

---

## 3. Android — ejecución posterior

- **Comando:** `cd android && gradlew :app:testDebugUnitTest`
- **353 tests, 0 fallos, 0 omitidos**
- **Informe HTML:** `android/app/build/reports/tests/testDebugUnitTest/index.html`

Correcciones: `ProgramarAlertaViewModelTest`, `AuthRepositoryTest`, `LocalPrivacyPolicyTest`, `ReglasResumenInicioTest`, `CoordinadorRegistroVehiculoTest` (ver `MATRIZ_REGRESION_MODULOS.md`).

---

## 4. CI

- **Workflow:** `.github/workflows/mycar-ci-tests.yml`
- **Servicio:** `postgres:17-alpine` con bases `mycar_mvp`, `mycar_mvp_test_ci0001`, `mycar_rf01_test_ci0001`, etc.
- **Jobs:** `mvn -B test` con variables `MYCAR_*` definidas + flags PG donde aplica; `gradlew :app:testDebugUnitTest`
- No modifica workflows de backup Neon/Supabase.

---

## 5. Brechas para nota máxima (software)

| Brecha | Responsable |
|--------|-------------|
| Evidencia semana 14 (avance + retro docente) ausente en repo | Equipo — aportar sin fabricar |
| Ejecutar anexo PG completo en máquina con Docker + flags | Opcional documentado en `JUSTIFICACION_TESTS_OMITIDOS.md` |
| Reporte único | **Este documento** |