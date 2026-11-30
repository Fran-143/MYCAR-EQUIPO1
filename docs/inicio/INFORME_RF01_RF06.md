# Informe RF01–RF06 — MyCar

Fecha: 2026-11-05. Rama de trabajo actual.

## A. Estado de RF01 a RF06

| RF | Previo | Errores / gaps | Cambios | Estado final |
|----|--------|----------------|---------|--------------|
| RF01 | OTP + validadores + FREE atómico | Visual menor vs PDF (Excel manda nombre/apellido) | Bienvenida alineada a paleta `#12285F`/`#F0F5FA`; sin teléfono demo | **COMPLETO Y VALIDADO** (unitarios RF01 existentes) |
| RF02 | Login JWT OK | Sin “Olvidé…”; solo rol USUARIO en BD | Link recuperación; panel ADMIN no aplica (CHECK `codigo_rol='USUARIO'`) | **COMPLETO** para USUARIO; ADMIN documentado fuera de esquema MVP |
| RF03 | Ausente | — | API `/api/v1/auth/recuperacion/*`, tabla `codigo_recuperacion`, UI flujo completo | **IMPLEMENTADO** (unitarios RecoverPasswordTest) |
| RF04 | Stub Perfil | Sin GET/PUT; saludo sin nombre | GET/PUT `/api/v1/perfil`, pantallas Perfil/Datos/Editar, saludo Inicio | **IMPLEMENTADO** (unitarios ManageProfile/PerfilValidator) |
| RF05 | Ausente | — | POST `/api/v1/perfil/contrasena` + UI desde Perfil | **IMPLEMENTADO** |
| RF06 | Logout AuthGate | Diálogo fuera de Perfil | Diálogo en Perfil (copy PDF); barra AuthGate retirada; `executeLogout` local-first | **IMPLEMENTADO** |

## B. Frontend

- Pantallas nuevas: `features/perfil/ui/PerfilScreens.kt`, `RecoveryScreens.kt`.
- Reutilizado: `AuthRepository.logout`, `RegistrationValidator`, Retrofit autenticado de `CuentaVehiculos`, navegación `SecundariaMyCar.PERFIL`.
- Paleta PDF: navy `#12285F`, teal `#007E98`, fondo `#F0F5FA`, éxito verde suave.
- Menú Perfil: opciones fuera de RF01–06 aparecen como “Próximamente” sin simular persistencia.
- Diferencias visuales pendientes: iconografía fina del PDF (campana/avatar header Perfil) simplificada; toggles de notificaciones no activos a propósito.

## C. Backend

| Método | Ruta | Notas |
|--------|------|-------|
| GET | `/api/v1/perfil` | Bearer; datos del titular |
| PUT | `/api/v1/perfil` | `nombre`, `apellido`, `fechaNacimiento` |
| POST | `/api/v1/perfil/contrasena` | actual + nueva + confirmación |
| POST | `/api/v1/auth/recuperacion/emitir` | público; anti-enumeración |
| POST | `/api/v1/auth/recuperacion/verificar` | código 6 dígitos |
| POST | `/api/v1/auth/recuperacion/contrasena` | restablece + invalida códigos |

- Validación personal reutiliza `RegistrationValidator.validatePersonalData` / `isValidPassword`.
- Hash Argon2id (`registrationPasswordEncoder`).
- Migración: `V13__rf03_codigo_recuperacion.sql`.

## D. Persistencia

- RF04: `UPDATE mycar.usuario SET nombre, apellido, fecha_nacimiento` filtrado por `id_usuario` de sesión y `ACTIVA`.
- Verificación automática: `ManageProfileTest.updatePersistsValidatedNombreApellidoAndBirth`.
- Verificación E2E contra PostgreSQL: **NO EJECUTADA** en este entorno (requiere DB disposable + backend levantado + app).

## E. Pruebas

Ejecutadas:

- Backend: `ManageProfileTest`, `ProfileWebTest`, `RecoverPasswordTest`, `RegistrationValidatorTest` — OK.
- Android (objetivo): `PerfilValidatorTest`, `LogoutTest` — ver resultado de Gradle en la sesión.

NO EJECUTADAS (marcar como tales):

- Flujo manual dispositivo: Registro → Login → Perfil → Editar → Guardar → Cambiar contraseña → Cerrar sesión.
- Comparación visual automatizada vs PDF.
- Pruebas de integración JDBC RF04/RF03 con `MYCAR_RF0x_TEST_URL`.
- Acceso ADMINISTRADOR (no soportado por esquema).

Limitaciones: carpeta `MyCar_Referencias_RF01_RF06` no encontrada; se usó el PDF renderizado en `docs/inicio/ref_pdf_rf01_rf06/`.
