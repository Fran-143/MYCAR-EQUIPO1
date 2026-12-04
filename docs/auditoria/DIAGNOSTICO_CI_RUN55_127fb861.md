# Diagnóstico CI — Run #55 (`127fb861`) + corrección

**Workflow:** MyCar CI — pruebas obligatorias  
**Run:** https://github.com/Fran-143/MYCAR-EQUIPO1/actions/runs/47009983904  
**Commit evaluado (rojo):** `127fb861`  
**Artefacto analizado:** `backend-surefire.zip` (Downloads)  
**Android #55:** OK · **APK 1.0.56:** sin cambios ni regeneración

---

## Resumen ejecutivo

| Ítem | Valor |
|------|-------|
| Surefire CI | tests=900 failures=1 errors=2 skipped=0 |
| Causa común V26/RF34 | `CURRENT_DATE` (sesión UTC) > hoy `America/Lima` → `tr_validar_mantenimiento` |
| Causa EA08 | Sin alerta anulable en BD (seed UTC fallido / contaminación `mycar_mvp`) |
| Relación BUG01–03 | **Ninguna** (mismo 1f+2e desde run #53) |
| Verificación local | **Tests run: 4, Failures: 0, Errors: 0** (BUILD SUCCESS) |

---

## 1. Stack traces exactos (rojo CI)

### 1.1 `AnularAlertaEa08LocalIT` — FAILURE

```
AssertionFailedError: Se requiere al menos una alerta anulable en mycar_mvp ==> expected: not <null>
  at AnularAlertaEa08LocalIT.anulaConMotivoEIdempotenciaPorIdOperacion(AnularAlertaEa08LocalIT.java:46)
```

Evidencia: `docs/auditoria/ci55_rojo/backend.alertas.service.AnularAlertaEa08LocalIT.txt`

### 1.2 `V26IsolatedMigrationTest` — ERROR

```
PSQLException: ERROR: Fecha de mantenimiento no puede ser futura
  Where: PL/pgSQL function tr_validar_mantenimiento() line 12 at RAISE
  at V26IsolatedMigrationTest.insertMant(... CURRENT_DATE ...)
```

Evidencia: `docs/auditoria/ci55_rojo/backend.db.V26IsolatedMigrationTest.txt`

### 1.3 `Rf34TalleresPostgresTest` — ERROR

```
UncategorizedSQLException / PSQLException: ERROR: Fecha de mantenimiento no puede ser futura
  Where: PL/pgSQL function tr_validar_mantenimiento() line 12 at RAISE
  at Rf34TalleresPostgresTest.crudSoftDeleteYFavoritoUnico(... CURRENT_DATE ...)
```

Evidencia: `docs/auditoria/ci55_rojo/backend.talleres.dao.Rf34TalleresPostgresTest.txt`

**Regla productiva (sin cambiar):** `V4__funciones_y_triggers_mvp.sql`  
`IF NEW.fecha_servicio > (clock_timestamp() AT TIME ZONE 'America/Lima')::DATE`

En CI (~01:15Z) la sesión Postgres usa UTC → `CURRENT_DATE` es el día UTC, mayor que la fecha Lima → rechazo legítimo.

---

## 2. Corrección mínima aplicada (solo tests / CI seed)

| Archivo | Cambio |
|---------|--------|
| `backend/.../V26IsolatedMigrationTest.java` | `fecha_servicio` con hoy Lima; placa única |
| `backend/.../Rf34TalleresPostgresTest.java` | `fecha_servicio` con hoy Lima |
| `backend/.../AnularAlertaEa08LocalIT.java` | BD preferente `MYCAR_EA08_JDBC_URL`; autosembrado Lima-safe; gate localhost |
| `.github/workflows/mycar-ci-tests.yml` | BD `mycar_ea08_test_*` + migrate; seed EA08 con fechas Lima |
| `scripts/ops/run_integration_tests_isolated.ps1` | Seed EA08 con fechas Lima |

**No** se desactivaron pruebas, **no** se relajaron aserciones de negocio, **no** se tocó Android/APK/Render/prod.

---

## 3. Verificación local aislada (verde)

Contenedor: `mycarequipo1-postgres-1` (PG 17, `127.0.0.1:5432`)  
BD: `mycar_mvp_test_v26_*` (vacía), `mycar_mvp_test_rf17_*`, `mycar_ea08_test_*`

```text
Tests run: 4, Failures: 0, Errors: 0, Skipped: 0
BUILD SUCCESS
```

Evidencias: `docs/auditoria/ci55_verde/` + `ci55_verde_focalizado.txt`

---

## 4. Compatibilidad APK 1.0.56

- Sin cambios en `android/`  
- Correcciones solo en tests/CI seed  
- Contrato API intacto  

---

## 5. Pendiente de autorización

Commit + push de estos cambios **requiere autorización explícita** del usuario (no ejecutados).
