# Informe — Planes con aprobación admin (MyCar 1.0.6)

**Fecha:** 2026-11-25  
**Veredicto:** LÓGICA APLICADA — E2E `usuario.demo` 13/13 PASS · APK 1.0.6 (77)

## Cambios

1. **Render** `mycar.planes.sandbox.activacion-inmediata` default **false** (deploy `19cb675` → `deploy/render-free`).
2. Solicitud (prueba o pago simulado) → `PENDIENTE_APROBACION` · plan sigue FREE hasta admin.
3. Prueba gratuita: **1 vez** por cuenta (aunque se rechace).
4. Pago simulado: **varias veces** tras rechazo/apagar.
5. Botón **Apagar plan** solo con Premium prueba/sandbox activo; desaparece en FREE.
6. **Perfil**: resumen de plan, cupo y restricciones Free.
7. Cuenta demo: `usuario.demo@mycar.test` (misma clave que QA en `%LOCALAPPDATA%\MyCar\usuario-demo-planes.json`).

## Pruebas (`test_planes_aprobacion_demo.py`)

| ID | Resultado |
|----|-----------|
| T1 FREE + CTAs | PASS |
| T2 solicitud prueba pendiente | PASS |
| T3 segunda prueba bloqueada | PASS |
| T4 rechazo + prueba consumida | PASS |
| T5 pago sim pendiente (no Premium) | PASS |
| T6 aprobación → Premium sandbox | PASS |
| T6b puedeCancelarAdmin=true | PASS |
| T7 Apagar → FREE + aviso | PASS |
| T7b botón oculto en FREE | PASS |
| T7c pago de nuevo OK | PASS |
| T7d prueba sigue bloqueada | PASS |
| T8 2º pago aprobado | PASS |
| T9 cupo Premium 20 | PASS |

## Artefactos

- APK: `dist/release/MyCar-v1.0.6-release.apk`
- Backend: `https://mycar-backend-1dxi.onrender.com`
- Sin GitHub Release.
