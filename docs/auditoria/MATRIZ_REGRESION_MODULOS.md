# Matriz de regresión por módulo — cierre rúbrica

**Fecha:** 2026-12-01  
**Rama:** `cierre/rubrica-estandar-esperado`

| Módulo | Antes | Modificación | Después | Prueba | Resultado |
|--------|-------|--------------|---------|--------|-----------|
| Autenticación / login | LoginFlow 3 FAIL | Ajuste expectativas restricción activa | Suite verde | `LoginFlowTest` | OK |
| Auth Android | AuthRepository 2 FAIL | Gson error body + vault mocks | Parse estable | `AuthRepositoryTest` | OK |
| SOAT | Validador regex inválido | Escape patrón catálogo | Sin PatternSyntaxException | `ValidadorSoatTest` | OK |
| Catálogo aseguradoras | Recursión `perfil` | Corrección servicio | Context tests cuentas estables | `mvn test` (cuentas) | OK |
| Push / outbox | 2 FAIL stub vigencia | Alineación stub fechas | Coherente con dominio | `OutboxPushServiceTest` | OK |
| Alertas Android | 7 FAIL ProgramarAlerta | `kmObjetivoTexto` + VM | 353/0 Android | `ProgramarAlertaViewModelTest` | OK |
| Privacidad local | Hash texto aprobado | Actualización hash recurso | Coincide bundled | `LocalPrivacyPolicyTest` | OK |
| Inicio / resumen | Orden alertas | Sort en reglas | Prioridad vencidas/proximas | `ReglasResumenInicioTest` | OK |
| Registro vehículo UI | Color case-sensitive | Normalización case | Reenvío 404 consistente | `CoordinadorRegistroVehiculoTest` | OK |
| Notificaciones RF46 | BE sin `leer-todas` | Controller + service + DAO | Contrato REST completo | `NotificacionesControllerTest` | OK |
| Monitoreo backend | Sin framework | `OperacionCriticaLogger` + filter + logback | 37 archivos; matriz 98 filas (`_scan_monitoreo.py`) | `OperacionCriticaLoggerTest` | OK |
| Matriz RF cierre | RF23/48 DEFECTUOSO | PARCIAL (ops prod pendiente) | 11+50+2=63 | `MATRIZ_RF_FINAL.csv` | OK |
| RF58 monitoreo | suspender → RF58 | RF59 CUBIERTO; RF58 N/A lectura | Matriz regenerada | `CuentaAdminService` | OK |
| Seguridad Android | backup/cleartext permisivos | Manifest + network XML + rules | Hardening P0 | Revisión manifest + config | OK |
| CI | Sin tests obligatorios | `mycar-ci-tests.yml` | PR/push ejecutan suites | Workflow YAML | Configurado |