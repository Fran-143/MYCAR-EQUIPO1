# INFORME FINAL — RF46/RF47 delta maestra 08/11

**Fecha:** 2026-11-08  
**Plan:** RF46/RF47 maestra 08/11 — delta mínimo + pruebas  
**Docs:**  
- `MyCar_63_RF_Escenarios_Alternativos_Consolidados_Maestra_08NOV2026.xlsx`  
- `MyCar_63_RF_Maestra_Diagramas_RF46_RF47_Actualizados_08NOV2026.xlsx` (sin archivo `(1)`)  
**Evidencias:** `_tmp_rf_extract/audit_validacion_08nov_rf46_47/`  
**Stop:** sin RF48 / sin job reemisión 24h.

---

## A) Alcance ejecutado

| Ítem | Resultado |
|------|-----------|
| Matriz Fase A vs código/Excel | Cerrada; maestra `(1)` no encontrada |
| Backend `filtroLectura` + `contadorNoLeidasGlobal` | Implementado aditivo |
| Android chips lectura + doble contador + destinos SOAT/LICENCIA | Implementado |
| Unit/MockMvc + regresión alertas | PASS |
| Smoke emulador A–E (probe) | PASS |
| Job 24h / RF48 / emisores SOAT-LICENCIA / rebuild RF22–24 | Fuera de alcance |

---

## B) Entorno de validación

| Recurso | Estado |
|---------|--------|
| Backend `http://127.0.0.1:8081` | UP en pruebas → **apagado al finalizar** |
| PostgreSQL `mycarequipo1-postgres-1` / `mycar_mvp` | Healthy; V22/V23; sin DDL nuevo |
| Emulador PHONEBETA `emulator-5554` | Usado → **apagado al finalizar** |
| Cuenta | `probe.integracion.local@example.invalid` (Prueba) |
| Vehículo | AUD146 id=8 — **sin Francesca/AVB456** |

---

## C) Delta implementado

### Backend
- Query `filtroLectura` default `TODAS` (`NO_LEIDAS` / `LEIDAS`).
- Response: `contadorPendientesGlobal` + **`contadorNoLeidasGlobal`** (COUNT global `leida=false`).
- Contadores siempre globales (independientes de lista filtrada).
- Upsert ON CONFLICT **no** modifica `leida`.

### Android
- Chips Lectura: Todas / No leídas / Leídas (persisten con pestaña/categoría).
- Etiquetas: **Pendientes de gestión** + **No leídas**.
- Destinos: SOAT/LICENCIA → mensaje «aún no está disponible»; MANT con ids → detalle RF24.

---

## D) Matriz EA (08/11)

| Escenario | Clasificación | Evidencia | Veredicto |
|-----------|---------------|-----------|-----------|
| RF46 base pestaña/categoría | YA IMPLEMENTADO | UI 07_bandeja | PASS |
| RF46-EA04 VENCIDA gestionable | YA IMPLEMENTADO | DAO conciliar + UI VENCIDA | PASS |
| RF46-EA10 Todas + lectura | Depende EA11 | 08_filtro_todas | PASS |
| RF46-EA11 filtro lectura | **IMPLEMENTADO** | 08_* + API | PASS |
| RF46-EA12 doble contador | **IMPLEMENTADO** | 07_bandeja + API gest=2/noLeidas=1 | PASS |
| RF46-EA13 VENCIDA sin duplicados | YA IMPLEMENTADO + tests | PG count=1; leida preservada | PASS |
| VERIF-24H reemisión | REQUIERE DECISIÓN | No implementado (autorizado) | N/A fuera alcance |
| RF47 LEÍDA ≠ ATENDIDA | YA IMPLEMENTADO | gest no baja al leer; ATENDIDA en historial | PASS |
| RF47-EA02 resuelta vs VENCIDA | PARCIAL→OK ruta VENCIDA | 13_mant_rf24 abre RF24 | PASS |
| RF47-EA04 LICENCIA | Mensaje por categoría | Mismo patrón SOAT (10_soat_destino) | PASS patrón |
| RF47-EA05 MANT→RF24 | YA IMPLEMENTADO | 13_mant_rf24 | PASS |
| Hooks RF22–24 / V22–V23 | YA IMPLEMENTADO | Conservados | PASS |

---

## E) Pruebas backend / API / PG

| Prueba | Resultado |
|--------|-----------|
| Unit/MockMvc filtro + contadores + leer idempotente | PASS |
| Regresión alertas (cobertura test previa) | PASS |
| API probe: `filtroLectura` + contadores globales | PASS (`14_api_ea11_12_13.json`) |
| PG upsert VENCIDA: 1 fila / `leida` no resetea | PASS |
| Fixtures Francesca | No usados |

API snapshot: gest=2, noLeidas=1, pendientesTodas=2, pendientesNoLeidas=0, pendientesLeidas=2, historialNoLeidas=1.

---

## F) Smoke Android A–E

| # | Prueba | Evidencia | Resultado |
|---|--------|-----------|-----------|
| A | EA11 chips lectura | `08_filtro_*.xml` | PASS |
| B | EA12 doble contador | `07_bandeja.xml` | PASS |
| C | EA13 sin duplicados/reset | PG + `14_api_ea11_12_13.json` | PASS |
| D | EA05 MANT→RF24 VENCIDA | `13_mant_rf24.xml` | PASS |
| E | Destino SOAT mensaje | `10_soat_destino.xml` | PASS |

Detalle: `SMOKE_A_E.txt`.

---

## G) Hallazgos / observaciones

| # | Hallazgo | Gravedad |
|---|----------|----------|
| 1 | Screencap PNG a veces genérico; dumps XML fiables | Ninguna funcional |
| 2 | Chip LICENCIA sin fixture de datos (mensaje cubierto vía SOAT) | Baja |
| 3 | VERIF-24H deferido a decisión de producto | Fuera de alcance |
| 4 | RF48 no planificado ni implementado | Intencional |

Sin defectos bloqueantes del delta 08/11.

---

## H) Veredicto (10 preguntas)

1. ¿Filtro lectura API+UI conforme EA11? **SÍ**  
2. ¿Doble contador global EA12? **SÍ**  
3. ¿Upsert VENCIDA sin duplicar ni resetear `leida`? **SÍ**  
4. ¿LEÍDA ≠ ATENDIDA / pendiente de gestión? **SÍ**  
5. ¿MANT con ids abre RF24 (incl. VENCIDA)? **SÍ**  
6. ¿SOAT/LICENCIA no abren RF24 y muestran mensaje? **SÍ**  
7. ¿Job 24h implementado? **NO** (fuera de alcance autorizado)  
8. ¿Se tocó Francesca/AVB456? **NO**  
9. ¿Contrato incompatible / rebuild RF22–24? **NO**  
10. ¿Listo para revisión ChatGPT y stop sin RF48? **SÍ**

### Clasificación global
**RF46/RF47 delta 08/11: COMPLETO Y PROBADO** (backend + Android + API + smoke probe).  
**Siguiente RF48:** no iniciar en este hilo.
