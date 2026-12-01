# Justificación de tests omitidos (backend) — cierre MYCAR

**Fecha:** 2026-12-01  
**Evidencia PG aislado:** `docs/auditoria/_backend_pg_integration.txt` → **tests=881 failures=0 errors=0 skipped=0 exit=0**

---

## 1. Resultado con PostgreSQL aislado (obligatorio del cierre)

| Escenario | Ejecutados | Fallos | Errores | Omitidos |
|-----------|------------|--------|---------|----------|
| Docker `postgres:17` + BD desechables + flags CI | **881** | **0** | **0** | **0** |

Script: `scripts/ops/run_integration_tests_isolated.ps1`  
CI: `.github/workflows/mycar-ci-tests.yml` (postgres:17-alpine, Flyway previo, Hikari acotado)

**No** se eliminaron ni desactivaron pruebas para obtener verde.  
**No** se usó Neon de producción.

---

## 2. Baseline sin flags PG (desarrollo diario)

| Escenario | Ejecutados | Omitidos | Notas |
|-----------|------------|----------|-------|
| `mvn test` sin flags/env IT | ~870 | ~219 | Gates por diseño |

Los omitidos del baseline **no** son regresiones: JUnit 5 deshabilita cuando falta PG/flags.

### 2.1 `LocalPostgresGate`

`Socket.connect(127.0.0.1, 5432)` ≤400 ms. Sin contenedor → skip esperado.

### 2.2 `@EnabledIfSystemProperty`

`mycar.db.tests`, `mycar.rf08/18/21/34.tests`, `mycar.catalogo.tests`, `mycar.sesion.vehiculos.tests`, `mycar.cuentas.rf.tests`, `mycar.rf24.ea08.local`, etc.

### 2.3 `@EnabledIfEnvironmentVariable`

`MYCAR_RF01/02/06_TEST_URL`, `MYCAR_V26/V27_JDBC_URL`, `MYCAR_CATALOGO_TEST_URL`, etc. — BD desechable por dominio.

### 2.4 Exclusión opcional legítima (no contada en suite PG)

| Caso | Justificación |
|------|----------------|
| `MYCAR_V26_DUP_JDBC_URL` | Rama opcional dentro de `V26IsolatedMigrationTest` para fail-fast por teléfono duplicado; sin segunda BD no se ejecuta ese bloque (el resto del test sí corre). |

---

## 3. Android

`:app:testDebugUnitTest` — **353 / 0 / 0 / 0** en cierre.
