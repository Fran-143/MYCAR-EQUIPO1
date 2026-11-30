# VEREDICTO — Push funcionales MyCar
**Fecha corte:** 2026-11-25T02:35 America/Lima  
**Cuenta:** `usuario.pruebas.mycar@example.com`  
**Dispositivo:** Samsung `RFCX406KNYW` · APK `com.mycar.app` v64  
**Backend:** `https://mycar-backend-1dxi.onrender.com`  
**CF Worker:** `mycar-alertas-cron` · crons `10 5` / `0 10` UTC · `EVAL_MODO=COMPLETO`

---

## Distinción de capas

| Capa | Qué prueba | Estado |
|---|---|---|
| Simulación local (reloj inyectado + FCM mock) | Evaluación → outbox → worker → filtros RF48 → sin duplicados | **PASS** (`20_rf23_local_sim_FINAL.txt` RESULTADO=PASS) |
| Producción — bandeja interna QA | Alertas reales MANT/SOAT/KM/LIC en API/app | **PASS** (12 notifs QA) |
| Producción — envío FCM recordatorio real | Render outbox → Firebase categoría real | **NO EJECUTADA** (fuera ventana 05:00–21:59 Lima; sin despacho manual autenticado) |
| Producción — recepción Samsung categoría real | Shade con MANT/SOAT/KM (no “prueba FCM”) | **NO EJECUTADA** |
| Cloudflare automático | Cron real post-05:00 Lima | **PENDIENTE** — captura one-shot programada 05:06 Lima (`MyCarCapturePushCron` → `40_captura_post_cron.ps1`) |

Hora al corte: **02:35 Lima** → ventana **cerrada**. Shade Samsung sin hits MANT/SOAT/KM (`24_shade_fuera_ventana.*`) — coherente con política nocturna.

---

## Tabla solicitada

| Categoría | Evaluación | Outbox | Firebase | Samsung | Navegación |
|---|---|---|---|---|---|
| Mantenimiento | **PASS** (local + bandeja QA) | **PASS** local / **NO EJECUTADA** prod | **NO EJECUTADA** | **NO EJECUTADA** | parcial (bandeja app) |
| SOAT | **PASS** (QAA101 PROXIMA; QAB202/QAC303 VENCIDA + bandeja) | **PASS** local / **NO EJECUTADA** prod | **NO EJECUTADA** | **NO EJECUTADA** | **PASS** (tap → módulo SOAT; `09_nav_soat.png`) |
| Kilometraje | **PASS** (2 RF43 bandeja; alerta id=55 PROGRAMADA→VENCIDA al subir km) | **PASS** local / **NO EJECUTADA** prod (noche bloqueó push inmediato) | **NO EJECUTADA** | **NO EJECUTADA** | parcial |
| Licencia (interna) | **PASS** (PROXIMA + notif interna) | **NO APLICA** | **NO APLICA** | **NO APLICA** | — |

---

## Controles

| Control | Resultado | Evidencia |
|---|---|---|
| RF48 QA ON (mant/soat/km + permiso CONCEDIDO) | PASS | `23_rf48_prefs.json` |
| RF48 off → no nuevos push (API) | PASS (sesión previa) | `05_rf48_*.json` |
| Preferencias restauradas QA | PASS | `05_rf48_restored.json` / `23_rf48_prefs.json` |
| Duplicados mismo día (sim) | PASS | `PASS mismo_dia_sin_duplicados` |
| Worker COMPLETO (sim) | PASS | `PASS worker_prod_COMPLETO` |
| CF config crons + paths | PASS | `22_cf_status.json` |
| Km→VENCIDA sin push nocturno | PASS (regla ventana) | `31_RESULTADO_KM_VENCIDA.md` |
| Captura post-cron 05:06 Lima | PROGRAMADA | schtask `MyCarCapturePushCron` |

---

## Logs clave (sim local)

```
eval1 modo=COMPLETO
push1 enviados=2 omitidosRf48=0
push2 enviados=0  (sin duplicados)
push3 enviados=1  (rebobinado 3d → nuevo recordatorio)
RESULTADO=PASS
```

---

## VEREDICTO

# **PUSH PARCIALMENTE VALIDADOS**

**Listo:** cadena lógica local (evaluación/outbox/worker/RF48/duplicados), datos QA de alertas, bandeja interna, nav SOAT, FCM genérico previo, CF desplegado, captura automática armada para el cron de las 05:00 Lima.

**Pendiente de evidencia real (bloquea “LISTOS”):** shade Samsung con push **MANTENIMIENTO / SOAT / KILOMETRAJE** emitidos por Render→Firebase dentro de ventana. No se declara RELEASE ni PASS de recepción real sin esas capturas.

Tras `40_*` a las 05:06 Lima, completar filas Firebase/Samsung de la tabla.
