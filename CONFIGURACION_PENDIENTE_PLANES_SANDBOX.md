# Configuración pendiente — Planes / Suscripciones (RF27–RF29 / RF57) v48

CURSOR solo programa. Tú configuras parámetros comerciales.

## Programación completada

- Catálogo FREE / PREMIUM
- Modalidades: `FREE`, `PRUEBA_GRATUITA`, `PAGO_SANDBOX` (modelo listo para `PREMIUM_PAGO_REAL`, no activable)
- Solicitudes con aprobación/rechazo administrativo (MFA)
- Pago sandbox **no** activa Premium hasta aprobación admin
- Vencimiento → FREE + conciliación de vehículos (principal ACTIVO)
- Admin UI con pestañas Solicitudes / Suscripciones
- Hotfix local + endpoints `local-test` (simulador)
- Job local de vencimiento (`mycar.planes.vencimiento-job`)

## Configuración pendiente del usuario

| Parámetro | Dónde | Estado |
|-----------|-------|--------|
| `precio_demo` / `moneda` / `periodicidad` | `mycar.plan` PREMIUM | `<PENDIENTE_DE_CONFIGURACION>` |
| `descripcion_beneficios` | `mycar.plan` | opcional |
| `contratacion_sandbox_habilitada` | `mycar.plan` PREMIUM | default false |
| `max_vehiculos_registrados` PREMIUM | ya en BD | no inventar cupo comercial nuevo |
| `mycar.planes.sandbox.vigencia` | env `MYCAR_PLANES_SANDBOX_VIGENCIA` | Duration ISO-8601 |
| `mycar.planes.prueba-gratuita.enabled` | env `MYCAR_PLANES_PRUEBA_ENABLED` | default false |
| `mycar.planes.prueba-gratuita.vigencia` | env `MYCAR_PLANES_PRUEBA_VIGENCIA` | `<PENDIENTE>` |
| `mycar.planes.prueba-gratuita.max-por-usuario` | env `MYCAR_PLANES_PRUEBA_MAX` | `<PENDIENTE>` (≥1) |
| Mercado Pago TEST credentials / URLs | env `MYCAR_MP_TEST_*` | `<PENDIENTE>` — no inventar |

Sin estos parámetros, los botones operativos quedan deshabilitados con mensaje de configuración pendiente.

## Script SQL demo local (no comercial)

```sql
UPDATE mycar.plan
SET precio_demo = 1.00,
    moneda = 'PEN',
    periodicidad = 'MENSUAL',
    descripcion_beneficios = 'Premium de prueba sandbox (no comercial)',
    contratacion_sandbox_habilitada = TRUE
WHERE codigo = 'PREMIUM';
```

```powershell
$env:MYCAR_PLANES_SANDBOX_VIGENCIA = "PT72H"
$env:MYCAR_PLANES_PRUEBA_ENABLED = "true"
$env:MYCAR_PLANES_PRUEBA_VIGENCIA = "PT48H"
$env:MYCAR_PLANES_PRUEBA_MAX = "2"
```

## Pruebas simulador local

Ver `scripts/probar_planes_aprobacion_v47.ps1` y guía Samsung v47.

## Pruebas pendientes Mercado Pago TEST

- Preferencia Checkout Pro real TEST
- Verificación S2S / webhook con firma
- Custom Tabs con `init_point` del backend

## Aislamiento producción

- `application-render.properties` / `neon`: sandbox, prueba gratuita, local-test y job vencimiento = false
- APK general: botones Próximamente (`LOCAL_TEST_TOOLS=false`)
