# Informe cierre gaps + EA RF01–RF06

Fecha: 2026-11-05.

## Alcance

- Excel 63: hojas RF01–RF06 (EA embebidos).
- Excel 68 EA: **fuera de alcance** (solo RF17–RF27).

## EA cubiertos (unitarios)

| RF | EA | Evidencia | Resultado |
|----|----|-----------|-----------|
| RF01 | EA1 correo/campos inválidos | `RegisterAccountTest.existingEmailDoesNotCreateAnything…` | CUBIERTO |
| RF02 | EA1 SUSPENDIDA / clave inválida | `LoginFlowTest.nonActiveCorrectPasswordIsDenied…` | CUBIERTO |
| RF02 | EA2 sin panel admin | Esquema `codigo_rol='USUARIO'` | CUBIERTO (diseño) |
| RF03 | EA1 código inválido/expirado/consumido | `RecoverPasswordTest.ea1*` | CUBIERTO |
| RF03 | cooldown reenvío 60s | `RecoverPasswordTest.emitCooldownBlocks…` | CUBIERTO |
| RF04 | EA1 inválido / cuenta ajena | `ManageProfileTest.ea1*` | CUBIERTO |
| RF04 | EA2 consulta en mismo RF | Flujo Perfil → Datos → Editar | CUBIERTO (UI) |
| RF05 | EA1 actual incorrecta / nueva débil | `ManageProfileTest.changePasswordRejectsWrongCurrent` + `ea1Weak…` | CUBIERTO |
| RF06 | EA1 sin datos tras cierre | `LogoutTest.executeLogoutFromPerfil…` + AuthGate `SIGNED_OUT` | CUBIERTO |

## Cambios de código en esta pasada

- RF03: cooldown 60s, `findLatest` + `creado_utc` en `CodeRow`.
- Android: mensajes `CODIGO_EXPIRADO` / `CODIGO_INVALIDO` en `RecoveryRepository`.
- Tests EA ampliados (perfil, recuperación, logout Perfil).

## Pruebas automatizadas ejecutadas en esta pasada

- Backend: `RecoverPasswordTest`, `ManageProfileTest`, `ProfileWebTest`, `RegisterAccountTest`, `LoginFlowTest`.
- Android: `LogoutTest` (incl. `executeLogoutFromPerfil…`), `RecoveryRepositoryTest`, `PerfilValidatorTest`.

## NO EJECUTADO

- E2E dispositivo físico / emulador con backend+Postgres.
- Integración JDBC RF03/RF04 con `MYCAR_RF0x_TEST_URL`.
- Comparación visual vs PDF.
