# Justificación de tests omitidos (backend) — cierre MYCAR

**Fecha:** 2026-12-01  
**Contexto:** `mvn test` en cierre → **870** ejecutados, **219** omitidos, **0** fallos (sin flags PG en máquina de cierre).  
**Referencia:** `REPORTE_PRUEBAS_SOFTWARE.md`, `backend/src/test/java/backend/testsupport/LocalPostgresGate.java`

Los omitidos **no** indican regresión oculta: JUnit 5 deshabilita la clase o método cuando no se cumple la condición.

---

## 1. `LocalPostgresGate` (`@EnabledIf`)

| Condición | `Socket.connect(127.0.0.1, 5432)` en ≤400 ms |
|-----------|-----------------------------------------------|
| **Propósito** | Evitar fallo de `ApplicationContext` cuando no hay PostgreSQL escuchando |
| **Ejemplos** | `BackendApplicationTests`, `CuentasRfLocalIntegrationTest`, `CatalogosVehiculoDaoTest` |
| **Cómo habilitar** | Levantar PG local (p. ej. contenedor `mycarequipo1-postgres-1` en 5432) |
| **Justificación skip** | En cierre sin contenedor PG activo: **omitido esperado** |

---

## 2. `@EnabledIfSystemProperty` — flags explícitos

| Propiedad | Valor requerido | Uso típico |
|-----------|-----------------|------------|
| `mycar.db.tests` | `true` | `MvpDatabaseTest`, `V8VerificacionCorreoSchemaTest` — Flyway completo en `mycar_mvp_test_*` |
| `mycar.rf08.tests` | `true` | Registro/listado/kilometraje vehículo contra PG |
| `mycar.rf18.tests` | `true` | Historial mantenimiento Postgres |
| `mycar.rf21.tests` | `true` | RF20/RF21 historial |
| `mycar.rf34.tests` | `true` | Talleres Postgres |
| `mycar.catalogo.tests` | `true` | DAOs catálogo mantenimiento / concurrencia |
| `mycar.rf24.ea08.local` | `true` | `AnularAlertaEa08LocalIT` |
| `mycar.sesion.vehiculos.tests` | `true` | `SesionVehiculosIntegrationTest` |

**Justificación skip:** Por diseño **opt-in** — no forzar Flyway ni JDBC real en cada `mvn test` de desarrollo.

**Habilitar (ejemplo):**

```text
-Dmycar.db.tests=true -DMYCAR_TEST_JDBC_URL=jdbc:postgresql://127.0.0.1:5432/mycar_mvp_test_local01 ...
```

---

## 3. `@EnabledIfEnvironmentVariable` — JDBC por RF

| Variable | Patrón URL | Suites |
|----------|------------|--------|
| `MYCAR_RF01_TEST_URL` | `jdbc:postgresql://127.0.0.1:…/mycar_rf01_test_*` | Registro / privacidad |
| `MYCAR_RF02_TEST_URL` | `…/mycar_rf02_test_*` | Auth, MFA admin |
| `MYCAR_RF06_TEST_URL` | `…/mycar_rf06_test_*` | Logout IT |
| `MYCAR_V26_JDBC_URL` | `jdbc:postgresql://…` | Migración V26 aislada |
| `MYCAR_V27_JDBC_URL` | `jdbc:postgresql://…` | Migración V27 / SOAT rollback IT |

**Justificación skip:** Cada RF puede usar BD desechable distinta; sin variables en el shell de cierre → skip.

**CI:** `.github/workflows/mycar-ci-tests.yml` define estas URLs contra `postgres:17-alpine`.

---

## 4. Reglas de seguridad de BD (complemento)

- `MvpDatabaseTest` rechaza URLs que **no** coincidan con `mycar_mvp_test_*` — protege Neon/`mycar_mvp` real.  
- Los skips por gate son preferibles a ejecutar contra prod.

---

## 5. Resumen por tipo de gate (cierre sin PG)

| Tipo de gate | Tests afectados (orden magnitud) | Skip en cierre |
|--------------|----------------------------------|----------------|
| `LocalPostgresGate` | Context + cuentas + catálogos | Sí |
| `mycar.db.tests` | MVP Flyway smoke | Sí |
| `mycar.rf08/18/21/34/catalogo/…` | IT por dominio | Sí |
| `MYCAR_RF01/02/06/V26/V27_*` | IT por RF / migración | Sí |
| Sin anotación condicional | Unitarios + mocks | **No** — 651 ejecutados OK |

**Total omitidos documentados en surefire:** 219.

---

## 6. Android

`:app:testDebugUnitTest` — **0 omitidos** en cierre (353/353 ejecutados).

---

## 7. Acción recomendada (no obligatoria para merge documental)

1. Docker PG 17 local (`mycarequipo1-postgres-1` o CI equivalente).  
2. Crear BD `mycar_mvp_test_<sufijo>` y exportar URLs según `MYCAR_TEST_LOCAL.md` / scripts del repo.  
3. Re-ejecutar con flags y adjuntar log a `docs/auditoria/_backend_pg_integration_run.txt` (ya existe captura parcial de referencia).