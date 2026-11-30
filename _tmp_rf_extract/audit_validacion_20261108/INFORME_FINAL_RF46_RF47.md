# INFORME FINAL — Validación RF46/RF47 (+ integración alertas)
**Fecha:** 2026-11-08  
**Referencias:**  
- `MyCar_63_RF_VERSION_MAESTRA_AUDITADA_CAMBIOS_MINIMOS_2026-11-07.xlsx` (Downloads)  
- `MyCar_63_RF_Escenarios_Alternativos_Corregidos_y_Cobertura.xlsx` (Downloads)  
- `_tmp_rf_extract/informe_RF46_RF47_20261108.txt`  
- EA índice: `_tmp_rf_extract/audit20261108_ea_INDICE_ESCENARIOS.txt`  
**Restricción:** sin cambios de código/migraciones en esta auditoría.

---

## 1) Estado del emulador y backend

| Recurso | Estado al cerrar informe |
|---------|--------------------------|
| Backend `http://127.0.0.1:8081` | UP durante pruebas → **apagado al finalizar** |
| PostgreSQL `mycarequipo1-postgres-1` | Healthy; Flyway **V22 + V23** aplicados en `mycar_mvp` |
| Emulador PHONEBETA (`emulator-5554`) | Usado → **apagado al finalizar** |
| Cuenta de prueba | `probe.integracion.local@example.invalid` (no se usó Francesca/AVB456) |
| Vehículo fixture | `AUD146` id=8, km final 12060 |

Esquema aislado previo `mycar_mvp_test_rf46_v23` sigue válido (tabla `notificacion` + índices). El backend en vivo se validó sobre `mycar_mvp` con fixtures **probe** (sin tocar datos de Francesca).

---

## 2) Pruebas Android ejecutadas

| # | Prueba | Evidencia | Resultado |
|---|--------|-----------|-----------|
| A1 | Login probe + Inicio | `07_home.xml` | PASS |
| A2 | Abrir bandeja (campana) | `08_bandeja` / `10_bandeja_inicial` | PASS |
| A3 | Contador global `Pendientes: 2` | UI dump | PASS |
| A4 | Filtro SOAT (sin MANT) + contador estable | `11_filtro_soat` | PASS (RF46 DCET / EA06) |
| A5 | Historial + filtro SOAT conservado + vacío | `12_historial_soat` | PASS (RF46 EA02/EA07) |
| A6 | Filtro Kilometraje vacío | `15_filtro_km_vacio` | PASS (RF46 EA06) |
| A7 | Abrir aviso MANT → Detalle alerta PROXIMA | `17_tras_abrir_mant` | PASS |
| A8 | Tras leer: UI `Leída`, DB `leida=t`, gestión `PENDIENTE`, alerta `PROXIMA` | `18_bandeja_post_leer` + SQL | PASS (RF47) |
| A9 | Re-leer (API) sin inconsistencia | API | PASS (RF47 EA03) |
| A10 | SOAT sin `idAlerta` → mensaje destino inválido | `20_soat_destino` | PASS (RF47 EA) |
| A11 | Alertas lista muestra `VENCIDA` | `21_alertas_vencida` | PASS |
| A12 | Bandeja refleja título vencido | `22_bandeja_final` | PASS |

Capturas: carpeta `_tmp_rf_extract/audit_validacion_20261108/` (`08`–`22`, dumps XML).

---

## 3) Resultados RF46

| Criterio maestra/EA | Evidencia | Veredicto |
|---------------------|-----------|-----------|
| Bandeja Pendientes/Historial | UI Android | OK |
| Filtros TODAS/MANT/SOAT/KM | UI (Licencia chip no verificado por scroll en dump) | OK con observación |
| Contador global no cambia al filtrar | 2→2 en SOAT/Historial/KM | OK |
| Estado vacío | Historial SOAT / KM | OK |
| No datos de otro usuario | Solo probe; sin filas Francesca | OK |
| EA03 error carga + Reintentar | No forzado (backend estable) | **NO EJECUTADO** |
| EA05 contador 99+ | No forzado (no 120 avisos) | **NO EJECUTADO** |
| EA08 filtro LICENCIA con aviso real | Sin emisor LICENCIA | **NO EJECUTADO** (chip presente en UI) |

**Clasificación RF46:** IMPLEMENTADO CON OBSERVACIONES  
(Observaciones: smoke EA03/EA05/EA08 no corridos; chip Licencia no ejercido con datos; copy vacío UI ≠ literal maestra «No tienes notificaciones por el momento» pero hay estado vacío claro.)

---

## 4) Resultados RF47

| Criterio | Evidencia | Veredicto |
|----------|-----------|-----------|
| Abrir no leída → LEÍDA | UI + SQL notif 5 | OK |
| Persistencia tras recargar | `18_bandeja_post_leer` | OK |
| Contador no baja solo por lectura | Sigue `Pendientes: 2` | OK |
| Alerta NO pasa a REALIZADA por leer | Alerta 21 seguía PROXIMA tras leer | OK |
| LEÍDA ≠ ATENDIDA | `estado_gestion=PENDIENTE` | OK |
| Reabrir / re-leer idempotente | API | OK |
| Destino inválido | Mensaje SOAT fixture | OK |
| EA01 ajena | Solo API unit previa; no UI | Cubierto en unit, no re-UI |

**Clasificación RF47:** COMPLETO Y PROBADO (UI+API+SQL en esta pasada)

---

## 5) Integración RF22–RF24

| Flujo | Resultado | Detalle |
|-------|-----------|---------|
| RF22 programar CAMBIO_ACEITE → PROGRAMADA | OK | alerta 21 |
| RF23 sync por km → PROXIMA + notif | OK | notif 5 creada por hook |
| RF22 OTRO + servicioOtro | OK API | alerta 22 PROXIMA + notif 13 |
| RF22 OTRO Android UI confirmación completa | **NO EJECUTADO** | Solo API en esta pasada |
| RF23 list/sync idempotente (3×) | OK | 1 notif por alerta (uq) |
| RF24 atender → REALIZADA + notif ATENDIDA | OK API | alerta 22 / notif 13 |
| RF24 atender con taller Android | **NO EJECUTADO** | Probe sin talleres (`rf34/talleres=[]`) |
| RF24 aviso visual VENCIDA | OK | UI Alertas `VENCIDA` + bandeja «vencido» |
| RF24-EA08 anular + idOperacion | OK API | alerta 23 ANULADA; sin avisos activos huérfanos |
| RF24-EA08 anular Compose UI + motivo | **NO EJECUTADO** | Teclado Compose histórico frágil; no forzado |

Duplicados: no. Mantenimiento histórico probe id=12 (atención OTRO) creado; sin tocar AVB456/Francesca.

---

## 6) Estado pruebas pendientes previas

| Pendiente anterior | Estado ahora |
|--------------------|--------------|
| RF22 OTRO UI completa | PARCIAL — API OK, UI no |
| RF24 atención con taller | BLOQUEADO en probe (sin talleres) |
| RF24 aviso visual VENCIDA | COMPLETO en UI Alertas |
| RF24-EA08 anulación UI motivo | PARCIAL — API OK, UI no |

---

## 7) Errores confirmados y gravedad

| # | Hallazgo | Gravedad | Propuesta mínima (sin implementar) |
|---|----------|----------|-------------------------------------|
| E1 | Copy vacío UI distinto al literal EA («No tienes notificaciones por el momento») | Baja / copy | Alinear strings a maestra si se exige literal |
| E2 | Chip LICENCIA no validado con datos reales | Baja | Generar fixture LICENCIA o emisor futuro |
| E3 | Screencap por redirect PowerShell a veces negro; dumps XML fiables | Ninguna funcional | Usar `cmd /c adb exec-out … > file` |

No se hallaron defectos funcionales bloqueantes RF46/RF47 en la ruta feliz Android.

---

## 8) Pruebas no ejecutadas y motivo

- RF46 EA03 (error de carga): requeriría tumbar API a propósito.  
- RF46 EA05 (99+): volumen artificial no creado.  
- RF46 EA08 con datos LICENCIA: sin emisor.  
- RF22 OTRO / RF24 taller / EA08 **desde UI Compose**: tiempo/teclado; API cubierta.  
- Login Francesca/AVB456: no usado (protección datos reales; sin credencial en entorno).  
- Backend apuntando a DB aislada en vivo: no se cambió datasource (restricción de no alterar config/código).

---

## 9) Estado final por RF

| RF | Clasificación |
|----|---------------|
| **RF46** | **IMPLEMENTADO CON OBSERVACIONES** |
| **RF47** | **COMPLETO Y PROBADO** |
| **RF22** | **IMPLEMENTADO CON OBSERVACIONES** (OTRO UI pendiente) |
| **RF23** | **COMPLETO Y PROBADO** (en esta pasada: sync+VENCIDA+hooks) |
| **RF24** | **IMPLEMENTADO CON OBSERVACIONES** (taller UI + EA08 UI pendientes) |
| **RF24-EA08** | **IMPLEMENTADO CON OBSERVACIONES** (API OK; UI motivo no re-ejecutada) |
| **V22+V23** | Compatibles (Flyway ambos success en `mycar_mvp`; aislado V23 OK) |

---

## 10) Recomendación RF48

**Sí, se puede continuar con RF48 (push/outbox)** con cautela:

1. RF46/RF47 bandeja interna ya valida consulta/lectura en Android.  
2. Antes de RF48: (opcional) alinear copy vacío y cerrar UI OTRO/EA08/taller en una pasada corta.  
3. RF48 no debe alterar LEÍDA≠ATENDIDA ni el contador de gestión PENDIENTE.  
4. No emitir SOAT/LICENCIA en RF48 hasta existir emisores de dominio.

---

## Evidencia clave (rutas)

- Dumps/capturas: `_tmp_rf_extract/audit_validacion_20261108/`  
- Log flujo RF46: `rf46_flow_log.txt`  
- Informe implementación previa: `_tmp_rf_extract/informe_RF46_RF47_20261108.txt`
