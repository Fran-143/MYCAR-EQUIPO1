# Informe de cierre — MyCar 1.0.4 (75)

**Fecha:** 2026-11-25  
**Veredicto:** RELEASE COMPILADA CON PRUEBAS PENDIENTES  
**APK:** MyCar 1.0.4 / versionCode 75 (sin nueva compilación en este cierre)  
**Deploy tip:** `16b28c4` → `origin/deploy/render-free` (incluye `4b90a5f`, `deff1b7`, `c99060c`)

---

## A. Despliegue activo de Render

- Health: `{"status":"UP"}` en `https://mycar-backend-1dxi.onrender.com/actuator/health`.
- `actuator/info` responde 403 (sin metadatos de commit públicos).
- Evidencia funcional de código post-`c99060c`/`deff1b7`:
  - Encolado mid-day `INMEDIATO_KM` al guardar km.
  - Worker outbox procesó filas a `ENVIADO` en ~11 s.
  - Purga RF62 de historial/lecturas tras `V54` + flag `mycar.rf62_purga`.
- Tip remoto verificado: `16b28c4` (RF43 filtra `ELIMINADO`). Propagación completa del último commit puede demorar en Free; no hay stamp de jar.

## B. Push real por kilometraje

| Paso | Resultado |
|------|-----------|
| Lectura previa &lt; objetivo | Sí (alerta 72 programada a 50 km; km actualizado a 60/45620 según cadena previa) |
| RF23 | Alerta **72** → **VENCIDA** (no confundir con PENDIENTE) |
| RF46 | Notificación interna asociada |
| outbox_push | Fila `MANT:72:2026-11-25:INMEDIATO_KM` creada al guardar km (no solo cron 05:00) |
| Worker / ventana Lima | Dentro de 05:00–21:59; procesó sin cron diario |
| Firebase | Aceptó tras token activo |
| Samsung | Sombra: `Mantenimiento vencido: Cambio de aceite` / `QAA101 · Cambio de aceite` |

**Bloqueo inicial:** tokens FCM u19 inactivos (`sin_tokens` / `TOKEN_INVALIDO`).  
**Mitigación:** re-login en Samsung → `PushTokenSync: registro token OK` → reencolar OMITIDO → `ENVIADO`.  
**Prueba FCM controlada:** `POST /dispositivos-push/probar` → `enviados=1`.

## C. Evidencia outbox_push

- id_outbox **10**: `ENVIADO`, clave `MANT:72:2026-11-25:INMEDIATO_KM`, actualizado ~19:36:49 UTC.
- También ENVIADO: 5–9 (otras alertas KM del mismo disparo).
- id 4 quedó `OMITIDO`/`sin_entrega` (intento previo con token inválido).

## D. Resultado Firebase

- `probar`: ok=true, tokens=1, enviados=1, invalidos=0.
- Despacho outbox 10: estado final `ENVIADO` (sin `ultimo_error`).

## E. Recepción en Samsung

- `dumpsys notification`: canal `mycar_alertas`, título **Mantenimiento vencido: Cambio de aceite**, texto con QAA101.
- Confirmación visual por dumpsys (no solo unit test). Al momento del informe el adb del Samsung quedó **offline** tras reinicio del daemon; no se reabrió shade en el último minuto.

## F. Cloudflare

- Worker `mycar-alertas-cron` desplegado (últimos uploads 2026-11-12).
- Crons UTC 10:05 / 10:00 alineados a ventana Lima; push mid-day ya no depende solo de ese cron.

## G–N. RF62 (vehículo 15 QAC303)

### Ejecución

1. PREP deps: mantenimientos=1, lecturasKm=1, alertas=3, soat=1, tive=0, foto=false.
2. CONFIRMAR → `estadoRegistro=ELIMINADO`.
3. SQL post-purga id=15: alertas/historial/notifs/mant/lecturas/correcciones/config_rf43/soat/tive = **0**.
4. RF48 global: `permiso=CONCEDIDO`, mantenimiento=true **conservado**.
5. RF43 global usuario: `ACTIVO` **conservado**.
6. QAA101 y QAB202 intactos.
7. Re-registro placa QAC303 → nuevo id **32**, km inicial 100, alertas/notifs/mant/soat=0.
8. config_rf43 nuevo: `INTERDIARIO`/`PAUSADO` (alta por registro, **no** hereda SEMANAL/próximo del eliminado).
9. Auditoría id=15 presente (`placa_snapshot`).
10. Cross-user eliminación id=1 → **404**.

### Huecos corregidos en este cierre

- **V54** + `set_config('mycar.rf62_purga')`: permite DELETE de `historial_alerta` y `lectura_kilometraje` solo en purga.
- DELETE `correccion_lectura_kilometraje` antes de lecturas.
- RF43 listado: filtro `estado_registro=VIGENTE` (commit `16b28c4`).
- Al registrar FCM: reencolar `OMITIDO`/`sin_tokens` recientes.

### Limitaciones observadas

- Re-registro bajo Free con ≥1 vigente y `limite=1` responde `LIMITE_FREE` (restricción legítima de cupo, no de placa). Prueba de placa libre hecha con cupo Premium temporal en cuenta QA; plan restaurado a Free.
- Vehículo ELIMINADO conserva fila con `estado_vehiculo=ACTIVO` + `estado_registro=ELIMINADO` (diseño soft). Listados operativos deben filtrar VIGENTE (RF43 corregido; verificar deploy vivo).
- Fotografías: candidato sin foto; borrado storage best-effort no ejercitado en esta corrida.

## O. Preferencias globales

Conservadas (RF48 + RF43 usuario ACTIVO).

## P. Fotografías / documentos

Sin foto/SOAT storage keys en QAC303 de prueba. Código post-commit `borrarLogicoHuerfano` permanece; no hay evidencia de objeto R2 borrado en esta corrida.

## Q. Nuevo registro misma placa

Permitido (id 32). Sin herencia operativa del id 15.

## R. Principal y cuotas

QAA101 sigue principal. Cupo Free: limite 1 (producto sin cambio). Cuenta QA ya excedía cupo históricamente; no se modificaron límites Free/Premium del código.

## S. Inicio (Samsung)

- Tras re-login: Home mostró QAA101, alertas Vencida/Próxima, nav Inicio/Vehículos/Historial/Alertas.
- Reglas cliente: máx. 3 alertas VENCIDA→PROXIMA→PENDIENTE; máx. 3 mant/talleres (código 1.0.4).
- Dump UI final **no completado** (adb offline). Pendiente re-verificación visual post-reconexión.

## T. Integridad referencial

Sin huérfanos operativos en id=15. Auditoría conservada. Soporte desvincula vehículo (código).

## U. Pruebas aprobadas

1. Deploy health + cadena push mid-day.
2. Push real alerta 72 → ENVIADO → shade Samsung.
3. RF62 purga completa QAC303.
4. Globales conservadas / otros vehículos intactos.
5. Re-registro placa limpia (con cupo).
6. Cross-user 404.
7. Ventana despacho diurna + worker.

## V. Pruebas fallidas / bloqueos

- Ninguna crítica de push tras re-token.
- Primer intento re-registro: `LIMITE_FREE` (esperado con cupo).

## W. Pruebas pendientes

1. Reconexión adb Samsung: shade + Inicio post-eliminación (conteos UI).
2. Confirmar en vivo que RF43 ya no lista id=15 tras deploy `16b28c4`.
3. E2E con foto/documento privado + verificación storage.
4. GitHub Release v1.0.0 (**no publicar** aún).

## X. Cambios de código

| Commit | Cambio |
|--------|--------|
| `4b90a5f` | RF62 purga KM/historial + reencolar sin_tokens |
| `16b28c4` | RF43 oculta ELIMINADO |
| Neon V54 | Triggers con flag `rf62_purga` |

APK Android: **sin cambios de artefacto**.

## Y. Estado final APK

MyCar **1.0.4** / **75** instalada en Samsung. No se generó otra APK.

## Z. Veredicto final

**RELEASE COMPILADA CON PRUEBAS PENDIENTES**

Motivo: push real y RF62 operativo verificados; faltan re-chequeo visual Inicio/shade con adb estable y confirmación post-deploy del filtro RF43. No declarar RELEASE VALIDADA ni publicar GitHub Release v1.0.0.

---

## Política de privacidad

- v1.0 §13.4 habla de eliminación lógica y posible conservación de históricos.
- Borrador **1.1** (`docs/propuestas/politica-privacidad-v1_1-rf62-borrador.md`) alinea RF62.
- **No publicado ni activado.**
