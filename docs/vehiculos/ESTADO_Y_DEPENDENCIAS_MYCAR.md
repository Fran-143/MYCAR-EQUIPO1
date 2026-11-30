# Estado y dependencias MyCar (matriz 63 RF)

Fecha de corte: **2026-11-06** (cierre RF34–RF37 + integración RF17/RF20).  
Fuentes: Excel maestro `MyCar_63_RF_VERSION_MAESTRA_RF16_2026-11-06.xlsx`, EA `MYCAR_68_EA_CONCILIADOS_LISTOS_PARA_CONGELAR_2026-11-04.xlsx`, código del repo.

## 1. Clasificación RF17–RF21 y RF34–RF37

| RF | Clasificación | Estado anterior | Estado nuevo |
|----|---------------|-----------------|--------------|
| RF17 | **COMPLETO (MVP + catálogo)** | Alta sin `id_taller`; UI «Sin taller» fijo | Selector Sin taller + ACTIVO; snapshot `nombre_taller`; no auto-favorito |
| RF18 | **COMPLETO Y PROBADO** | Lista OK | Sin cambio funcional; `taller` sigue texto (JOIN/coalesce) |
| RF19 | **COMPLETO Y PROBADO** | Detalle OK | Expone `idTaller` + nombre vía JOIN/`nombre_taller` legacy |
| RF20 | **COMPLETO (catálogo)** | Chips Mantener/Sin/**Escribir otro** (texto) | Mantener / Sin taller / **Seleccionar taller** ACTIVO; PATCH `idTaller`/`sinTaller` |
| RF21 | **COMPLETO Y PROBADO** | Soft ANULADO | Sin tocar taller |
| RF34 | **COMPLETO** | No existía | Alta taller ACTIVO (`POST /api/v1/rf34/talleres`) |
| RF35 | **COMPLETO** | No existía | Editar + `versionFila` 409 |
| RF36 | **COMPLETO** | No existía | Soft `INACTIVO` (retirar); **no es favorito** |
| RF37 | **COMPLETO** | No existía | Favorito atómico (un ACTIVO por usuario) + desmarcar |

**Corrección de trazabilidad:** en el maestro, RF17/RF24 citan el favorito como «(RF36)». Lo correcto es **RF37** (favorito). RF36 = retirar/soft delete. Documentado aquí; no cambia comportamiento.

**RF16:** congelado. **RF03/RF07:** no desarrollar.

Flags locales: `mycar.rf17/rf18/rf22/rf34.api-habilitada=true`.

## 2. Migración V20

`backend/src/main/resources/db/mvp/V20__rf34_talleres.sql`:

- Tabla `mycar.taller` (por usuario): nombre≤140, teléfono≤30, correo≤254, dirección≤200, notas≤500, `estado` ACTIVO|INACTIVO, `favorito`, `version_fila`.
- Índice único parcial: un favorito ACTIVO por usuario.
- CHECK: `favorito` ⇒ `estado='ACTIVO'`.
- `mantenimiento.id_taller` FK nullable; **se conserva** `nombre_taller` (V12) para legacy.
- Sin backfill inventado de IDs desde texto libre.
- Al asociar en RF17/RF20: `id_taller` + snapshot `nombre_taller = taller.nombre`.

## 3. Validaciones A / B / C

**A (Excel):** sesión/titularidad; nombre obligatorio; teléfono/correo si informados; ACTIVO para editar/retirar/favorito/selección nueva; soft delete; un favorito; Sin taller no bloquea; no auto-favorito ni auto-selección en RF17; RF20 solo taller/costo/obs.

**B (técnicas):** límites longitud arriba; `version_fila` → 409; índice único favorito; TX/FOR UPDATE en favorito y retirar; rechazo taller ajeno/inexistente/inactivo en selección nueva; Mantener conserva asociación aunque taller esté INACTIVO o solo haya texto legacy.

**C (documentar solo):** unicidad de nombre; migrar texto histórico a `id_taller`; desmarcar favorito sin menú si el producto no lo pide en PDF (API sí lo expone).

## 4. Matriz BCE RF34–RF37 ↔ código ↔ pruebas

| RF | Pasos (síntesis) | Código | Prueba |
|----|------------------|--------|--------|
| RF34 | Registrar ACTIVO, no favorito | `TallerService.registrar` + UI form | Unit + MockMvc + Postgres (si flag) |
| RF35 | Editar propio ACTIVO; 409 versión | `actualizar` + `versionFila` | Unit + MockMvc 409 |
| RF36 | Retirar soft; no borra mantenimientos | `retirar` → INACTIVO, favorito=false | Unit + Postgres soft delete |
| RF37 | Marcar/desmarcar; un favorito | `marcarFavoritoAtomico` / DELETE favorito | Unit + Postgres concurrente |
| RF17 | Selector + snapshot | `RegistroMantenimientoService` + Android | Unit (mock taller) + compile |
| RF20 | Mantener/Sin/Seleccionar | `HistorialMantenimientoService.modificar` + Android | `Rf20ModificarMantenimientoTest` + compile |

## 5. Pruebas ejecutadas (2026-11-06, cierre RF34)

### PASÓ (unit / MockMvc / compile)

| Suite | Casos |
|-------|-------|
| `ValidadorTallerTest` | Validación campos |
| `TallerServiceTest` | RF34–37 servicio |
| `TalleresControllerTest` | 200/400/401/404/409 + flag |
| `Rf20ModificarMantenimientoTest` | Incl. seleccionar catálogo + snapshot |
| `Rf21AnularMantenimientoTest` | Regresión |
| `HistorialMantenimientoControllerTest` | Regresión RF18/21 |
| `:app:compileDebugKotlin` | Compilación Android |

### NO EJECUTADO

| Ítem | Motivo |
|------|--------|
| `Rf34TalleresPostgresTest` (`-Dmycar.rf34.tests=true`) | Requiere BD temporal Postgres 17 + env `MYCAR_CATALOGO_TEST_*` |
| Instrumentados Android | Sin emulador/dispositivo en sesión |

### FALLÓ

Ninguna de las ejecutadas en esta entrega (unit/MockMvc/compile).

## 6. Archivos principales (esta entrega)

- `V20__rf34_talleres.sql`
- `backend/talleres/**` (DAO, servicio, API, seguridad, errores)
- Integración RF17/RF20 backend (`ContratoRf17`, registro, historial DAO/servicio)
- Android `features/talleres/**`; Historial→Talleres; RF17 selector; RF20 catálogo
- `scripts/iniciar_backend_integracion_local.ps1` → `mycar.rf34.api-habilitada=true`
- Tests: `ValidadorTallerTest`, `TallerServiceTest`, `TalleresControllerTest`, `Rf34TalleresPostgresTest`

## 7. Dependencias pendientes

1. Cierre MVP **RF22–RF25** (RF24 ya reutiliza selector RF17; no adelantar bloque alertas).  
2. **RF62** si se deja de hardcodear tipos.  
3. Condicionados: RF27, RF28–30, RF31–33, RF46–48, RF51+, RF65.  
4. (C) Migración opcional de `nombre_taller` legacy → `id_taller`.

## 8. Matriz 63 RF (síntesis resto)

| RF | Estado |
|----|--------|
| RF01–02,04–06,08–16 | Funcionales / RF16 congelado |
| RF03 | Existe; no tocar |
| RF07 | Pospuesto |
| RF17–21 | Completos (MVP + catálogo taller) |
| RF22–25 | Parcial / RF25 tab Talleres = catálogo RF34 |
| RF26/49/57 | Absorbidos |
| RF34–37 | **Completos** |
| RF27–33,38–48,51–66 | Ausentes o diferidos |

## 9. Fuera de alcance (reafirmado)

Cambios RF16, RF03/RF07, DELETE físico de talleres, backfill inventado de `id_taller`, bloque completo RF22–RF24, nueva pestaña en barra inferior.
