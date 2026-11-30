# Diagnóstico 8.1 — Integración RF17-EA02 → RF23 / RF24

Fecha: 2026-11-25  
Alcance: **revisión** (sin cambios a RF22 / RF23 / RF24 ni reescritura de EA02).  
Fuente: análisis local + [Diagnóstico RF17](4d919257-1a97-459e-85e8-ee7d4fe0f34f).

---

## Conclusión

**RF17-EA02 ya está integrado** al mismo camino RF22 (`ProgramarAlertaService` → `mycar.alerta`).  
**RF23 y RF24 las tratan sin distinción** (listado, sync, evaluación, atención).  
**No hay cambio indispensable** de filtros/estados/reglas de RF23/RF24 para cumplir 8.1.

---

## Implementado

| Requisito 8.1 | Estado |
|---|---|
| Persistir en estructura existente | OK — mismo `POST /api/v1/rf22/.../alertas` |
| Vincular al mantenimiento | OK — `idMantenimientoReferencia` |
| Aparecer en Mis alertas | OK — `listar` sin filtro por origen |
| Filtros RF23 existentes | OK |
| Criterios POR_TIEMPO / POR_KM / AMBOS | OK |
| Evaluación RF23 compartida | OK |
| Atender con RF24 | OK |
| Sin listado independiente | OK |
| Objetivos fecha/km | OK vía `DIAS` + `intervaloKm` → `fecha_objetivo` / `km_objetivo` |

### Flujo Android (EA02)
1. Recomendación → «Sí, crear alerta» / «No, solo guardar».
2. `MantenimientoViewModel.guardar(programarAlerta=true)` → registro RF17.
3. `crearAlertaDesdeRecomendacion` → `AlertasRepository.programar` (`DESDE_MANTENIMIENTO`, `DIAS`/`intervaloKm`).
4. Resumen con `alertaCreada` / `mensajeAlerta` (cliente).

Backend RF17 **no** crea alertas en la misma TX (documentado); el alta de alerta es el segundo HTTP.

---

## Huecos (no bloquean 8.1 básico; sin implementar aquí)

1. **No hay transacción única** mantenimiento+alerta → riesgo de mant OK / alerta fallida.
2. **Reintento** de alerta incierta post-RF17 incompleto vs RF22 puro.
3. **`alertaCreada` en API RF17** siempre `false` en servidor; la UI usa el flag del cliente.
4. **Sin pruebas E2E** dedicadas RF17→alerta.
5. **Docs** (`BLOQUE_RF22_RF23.md`) pueden seguir listando el enlace como pendiente.
6. **UI legacy** residual (`oferta` diálogo / `abrirProgramarDesdeRf17`) mayormente desactivada.

---

## Cambios indispensables para 8.1

**Ninguno.** Priorizar reutilización actual.

Si QA no ve una alerta RF17 en RF23: verificar éxito de `programar`, vehículo y filtro de estado — no alterar consultas RF23 sin nueva justificación.

### Cambios opcionales (requieren autorización explícita)
- Reintento / orquestación del 2.º paso.
- Tests integración `DESDE_MANTENIMIENTO`+`DIAS`.
- Actualizar docs y limpiar UI legacy.
- Endpoint compuesto RF17+alerta (impacto alto en contratos).

---

## Archivos clave

**Android:** `MantenimientoViewModel.kt`, `RegistrarMantenimientoScreen.kt`, `ResultadoMantenimientoScreen.kt`, `RemoteAlertasRepository.kt`, `AlertasViewModel.kt`, `AlertasScreen.kt`, `DetalleAlertaScreen.kt`, `MyCarNavigation.kt`

**Backend:** `ProgramarAlertaService.java`, `AlertasJdbcDao.java`, `SincronizarAlertasService.java`, `AtenderAlertaService.java`, `EvaluacionProgramadaAlertasService.java`, `ContratoRf22.java`, `ContratoRf17.java`

---

## Entrega paralela (UI + APK) — ya aplicada

- Sin `#id` de alerta en pantalla de éxito RF22.
- Confirmación RF17 / historial más compactos.
- APK: `dist/release/MyCar-v1.0.0-release.apk` · `versionName=1.0.0` · `versionCode=66` (instalada en Samsung).
