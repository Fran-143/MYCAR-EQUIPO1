# Matriz de requerimientos funcionales — MyCar (auditoría 2026-11-28)

## Fuente y reglas

- **Fuente maestra de nombres/códigos:** `docs/requisitos/MyCar_63_RF_AUDITADOS_PARA_CURSOR_2026-11-04 (1).xlsx` → hoja `INDICE_63_RF` (**63 vigentes**).
- **Absorbidos (NO APLICA como RF independientes):** RF26 → RF15/RF18; RF49 → RF46; RF57 → RF02.
- **Clasificación:** no se marca COMPLETO solo por existir una clase.
- **Alias de código (riesgo P1):** en implementación reciente se usa “RF62” para eliminación de vehículo y “RF43” para recordatorios KM; en el Excel esos códigos significan otra cosa (ver columna Alias).

Leyenda: **CV**=COMPLETO Y VERIFICADO · **ISV**=IMPLEMENTADO SIN VALIDACIÓN COMPLETA · **PAR**=PARCIAL · **PEN**=PENDIENTE · **BLO**=BLOQUEADO · **N/A**=NO APLICA

---

## Matriz (63 vigentes)

| RF | Nombre (Excel) | Alias en código/docs | Android | Backend | BD/mig | Tests vistos | Estado |
|----|----------------|----------------------|---------|---------|--------|--------------|--------|
| RF01 | Registrar usuario | — | Registration* | registro/* | V7+ | RegistrationValidator*, LocalPrivacy* PASS | **ISV** (OTP/Brevo E2E no re-probado) |
| RF02 | Iniciar sesión según rol | — | AuthGate, login | auth/login, MFA | — | LoginFlow*/Auth* existen | **ISV** |
| RF03 | Recuperar acceso | — | recovery UI | recuperacion/* | — | RecoverPasswordTest existe | **ISV** |
| RF04 | Actualizar datos personales | — | Perfil | perfil PUT | — | ManageProfile*/PerfilValidator* | **ISV** |
| RF05 | Cambiar contraseña | — | Perfil | perfil/contrasena | — | parcial | **ISV** |
| RF06 | Cerrar sesión | — | Logout | auth/logout | — | LogoutTest existe | **ISV** |
| RF07 | Eliminación cuenta 30 días | — | EliminarCuenta* | cuenta/eliminacion | — | CuentasRf07* | **ISV** |
| RF08 | Registrar vehículo | — | Registro vehículo | vehiculos registro | V* | CoordinadorRegistro*, RemoteRegistro* | **ISV** |
| RF09 | Consultar vehículos | — | listado | listado | — | ListadoVehiculosControllerTest | **ISV** |
| RF10 | Detalle vehículo | — | DetalleVehiculo* | detalle | — | RemoteDetalle* | **ISV** |
| RF11 | Actualizar datos vehículo | — | edición | ActualizacionVehiculo* | — | ActualizacionVehiculoServiceTest | **ISV** |
| RF12 | Estado operativo ACTIVO/INACTIVO | — | detalle/estado | EstadoOperativo* | — | EstadoOperativoVehiculoServiceTest | **ISV** |
| RF13 | Vehículo principal | — | UI principal | endpoints principal | — | parcial | **ISV** |
| RF14 | Actualizar kilometraje | — | Actualizar KM | RF14 + KilometrajePushHook | — | parcial; timeout fix en tip | **PAR** (coherencia push/alerta reciente) |
| RF15 | Historial kilometraje | — | historial km | lecturas | — | parcial | **ISV** |
| RF16 | Corregir kilometraje | — | corrección | correccion_lectura | — | parcial | **ISV** |
| RF17 | Registrar mantenimiento | — | RegistrarMantenimiento* | mantenimiento | — | parcial; alerta post-RF17 | **PAR** |
| RF18 | Historial mantenimiento | — | Historial* | historial | — | pantallas androidTest | **ISV** |
| RF19 | Detalle mantenimiento | — | DetalleMantenimiento* | detalle | — | parcial | **ISV** |
| RF20 | Modificar mantenimiento | — | edición | PATCH | — | parcial | **ISV** |
| RF21 | Anular mantenimiento | — | anular | anulación | — | Anular* IT local | **ISV** |
| RF22 | Programar alerta | — | ProgramarAlerta* | ProgramarAlertaService | — | parcial | **PAR** |
| RF23 | Consultar/evaluar alertas | — | AlertasScreen | sync + cron CF | — | SincronizarAlertasServiceTest; Worker LIVE | **PAR** (prod depende Free/cron) |
| RF24 | Atender alerta + contacto | — | detalle alerta | atender | V26 talleres | parcial; E2E contacto pendiente | **PAR** |
| RF25 | Historial integral vehículo | — | parcial UI | consultas | — | poca evidencia unificada | **PAR** |
| RF27 | Exportar historial PDF | (a veces confundido con planes) | export | ExportarHistorial* | — | ExportarHistorialPdf* tests | **ISV** |
| RF28 | Consultar planes | Planes UI | PlanesController | — | parcial | **ISV** |
| RF29 | Contratar Premium | sandbox “RF27” coloquial | solicitudes | PlanesService sandbox | — | sin cobro real | **PAR** (pagos reales: bloqueo de alcance) |
| RF30 | Estado suscripción | mia/suscripcion | PlanesController | — | parcial | **ISV** |
| RF31 | Registrar SOAT | — | SOAT UI | soat | docs privados | parcial | **ISV** |
| RF32 | Actualizar SOAT | — | SOAT | soat update | — | parcial | **ISV** |
| RF33 | Recordatorio vencimiento SOAT | (código talleres a veces RF33–36) | prefs/alertas SOAT | alertas SOAT | — | parcial | **PAR** |
| RF34 | Registrar taller | — | talleres | rf34/talleres | V26 | TallerServiceTest, Validador* | **ISV** |
| RF35 | Modificar taller | — | talleres | PUT | — | parcial | **ISV** |
| RF36 | Retirar taller | — | talleres | delete/favorito | — | parcial | **ISV** |
| RF37 | Favorito taller | — | talleres | favorito | — | parcial | **ISV** |
| RF38 | Foto perfil registrar | — | SelectorFoto* | fotos perfil | Supabase/fake | FotoPerfilServiceTest | **ISV** |
| RF39 | Foto perfil actualizar | — | idem | idem | — | idem | **ISV** |
| RF40 | Foto perfil eliminar | — | idem | DELETE | — | idem | **ISV** |
| RF41 | Compartir info pública vehículo | — | share PDF | CompartirVehiculo* | — | CompartirVehiculo*Test | **ISV** |
| RF42 | Registrar imagen vehículo | — | foto vehículo | fotos vehiculo | — | FotoVehiculoServiceTest | **ISV** |
| RF43 | Actualizar imagen vehículo | **¡NO confundir!** Código llama “RF43” a recordatorios KM | foto update | fotos | — | tests foto | **ISV** (imagen) |
| RF44 | Configurar recordatorios KM | Código/docs: “RF43” | RecordatoriosKm* | recordatorioskm/* | config_recordatorio_km | Frecuencia* PASS; eval service test | **PAR** (dedupe/push tip post-1.0.8) |
| RF45 | Eliminar imagen vehículo | — | UI | delete foto | — | parcial | **ISV** |
| RF46 | Consultar/filtrar notificaciones | — | NotificacionesScreen | NotificacionesController | notificacion | NotificacionesViewModelTest | **PAR** (fecha UI tip; prioridad) |
| RF47 | Marcar leída | — | bandeja | POST leer | — | parcial | **ISV** |
| RF48 | Preferencias notif externas | — | Preferencias | preferencias-notificacion | — | PreferenciasNotificacionViewModelTest | **CV** (unitario + security denyAll) |
| RF50 | Resumen Inicio | — | HomeScreen | resumen | — | ReglasResumenInicioTest PASS | **CV** (reglas); E2E datos reales **ISV** residual |
| RF51 | Registrar licencia | (a veces “RF51 seguridad cuenta” en otros docs) | LicenciaScreens | licencia | — | parcial | **ISV** |
| RF52 | Consultar licencia | Código “RF52” a veces = TIVE | Licencia | consulta | — | parcial | **ISV** |
| RF53 | Reactivar cuenta 30 días | — | ReactivarCuenta* | reactivacion | — | CuentasRf* | **ISV** |
| RF54 | Registrar TIVE | Docs tive: RF52 coloquial | TIVE UI | tive | — | ValidadorTiveTest PASS; IntegridadTiveTest | **ISV** |
| RF55 | Consultar TIVE | — | detalle TIVE | tive | — | parcial | **ISV** |
| RF56 | Actualizar TIVE | — | editar TIVE | tive update | — | parcial; EA matriz PENDIENTE | **PAR** |
| RF58 | Consultar usuarios (admin) | — | UsuariosAdmin* | admin/usuarios | — | CuentasRf55* | **ISV** |
| RF59 | Suspensión administrativa | — | admin usuarios | suspensión | — | parcial | **ISV** |
| RF60 | Supervisar suscripciones | — | SuscripcionesAdmin* | admin/suscripciones | — | parcial | **ISV** |
| RF61 | Atender incidencias soporte | — | admin incidencias | soporte admin | — | ValidadorSoporteTest | **ISV** |
| RF62 | Administrar catálogo tipos mantenimiento | **Código “RF62” = eliminación vehículo** | admin catálogos? | lectura `tipo_mantenimiento`; CRUD admin no evidenciado | seed | — | **PEN** (CRUD admin) |
| RF63 | Reportar incidencia general | Docs “RF63” VIN/soporte | Soporte UI | soporte | — | SoporteFormulario* | **ISV** |
| RF64 | Consultar incidencias/soporte | — | listado soporte | soporte consulta | — | parcial | **ISV** |
| RF65 | Eliminar vehículo (post-MVP Excel) | Implementado como “RF62” | Eliminar vehículo | EliminacionVehiculo* | V53, V54 | **0 tests**; riesgo outbox PENDIENTE huérfano (H-P1-09) | **PAR** (código sí; Excel post-MVP; E2E/purga outbox no) |
| RF66 | Solicitar corrección VIN | — | Soporte VIN | incidencias/vin | — | parcial | **ISV** |

### Absorbidos

| RF | Destino | Estado |
|----|---------|--------|
| RF26 | RF15 + RF18 | **N/A** |
| RF49 | RF46 | **N/A** |
| RF57 | RF02 | **N/A** |

---

## Conteos oficiales (63 vigentes — columna Estado de esta matriz)

| Estado | # | Códigos |
|--------|---|---------|
| COMPLETO Y VERIFICADO (CV) | **2** | RF48, RF50 |
| IMPLEMENTADO SIN VALIDACIÓN COMPLETA (ISV) | **48** | RF01–RF13, RF15–RF16, RF18–RF21, RF27–RF28, RF30–RF32, RF34–RF43, RF45, RF47, RF51–RF55, RF58–RF61, RF63–RF64, RF66 |
| PARCIAL (PAR) | **12** | RF14, RF17, RF22–RF25, RF29, RF33, RF44, RF46, RF56, RF65 |
| PENDIENTE (PEN) | **1** | RF62 (CRUD admin catálogo tipos; no confundir con eliminación) |
| BLOQUEADO (BLO) | **0** | — (pagos reales / DNI oficial: bloqueos de *alcance*, no códigos extra) |
| **Total** | **63** | |

### Notas de bloqueo de alcance (no suman al 63)

| Tema | Relación | Motivo |
|------|----------|--------|
| Cobro Premium real | RF29 | Sin pasarela; sandbox académico solamente |
| Validación DNI/licencia oficial | RF51 | Excel: post-MVP proveedor externo |
| Eliminación vehículo “aprobación post-MVP” | RF65 | Excel la marca post-MVP; código ya existe bajo alias “RF62” |

### Criterio CV (estricto)

Solo RF con (1) implementación clara y (2) prueba automatizada ejecutada o reglas unitarias PASS en esta auditoría **más** superficie acotada. El resto con código pero sin E2E/Samsung → ISV o PAR.