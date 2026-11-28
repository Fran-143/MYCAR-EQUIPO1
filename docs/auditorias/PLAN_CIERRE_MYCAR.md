# Plan de cierre MyCar — post-auditoría 2026-11-28

**Principio:** no ejecutar estas tareas hasta autorización humana. Mantener plan Free salvo decisión contraria.

---

## PRIMERO — Seguridad crítica / bloqueo de release

| ID | Qué | Por qué | Módulo | Prioridad | Dependencias | Prueba de cierre | Riesgo regresión | Cambia |
|----|-----|---------|--------|-----------|--------------|------------------|------------------|--------|
| C1 | Fijar baseline: commit Android + commit backend + APK firmada con mismo SHA documentado | Evita H-P1-01 desalineación | Release | P1 | Decisión de versión (¿1.0.8 o >?) | Tabla SHA+commit en Release notes | Medio | Docs + posiblemente APK (requiere OK) |
| C2 | Suite IDOR controlada usuario A≠B (vehículo, notif, SOAT/TIVE doc, foto firmada, soporte) | H-P1-05 / B-06 / B-07 | API | P1 | Cuentas ficticias Neon | 100% denegaciones 403/404 sin cuerpo ajeno | Bajo si solo tests | Tests |
| C3 | Restringir `POST /dispositivos-push/probar` y `probar-km` en prod | H-P1-03 abuso push | Push | P1 | Decisión producto | 403 para USER; admin/local-test OK | Bajo | Backend |
| C4 | Confirmar en Render `MYCAR_FOTOS_MODO`/`DOCUMENTOS` ≠ fake y buckets privados | H-P1-04 | Fotos/Docs | P1 | Acceso panel Render (humano) | Subida+lectura propia OK; ajena denegada | Medio | Infra env |
| C5 | `denyAll` o feature-flag duro para `/api/v1/ops/admin-bootstrap` | Defensa profundidad B-04 | MFA ops | P2→P1 si se duda del env | — | 404/403 siempre en prod | Bajo | Backend |
| C6 | Corregir orden purga RF62: OMITIR/actualizar `outbox_push` **antes** de borrar junctions; y tratar junction vacío como no vigente | H-P1-09 push fantasma | Eliminación/Push | P1 | Tests unitarios + caso desechable | Outbox del vehículo eliminado = OMITIDO/ENVIADO nunca PENDIENTE vivo | Medio | Backend |
| C7 | Decidir: apagar `planes.sandbox` / prueba gratuita en render **o** mantener académico con UI inequívoca + rate limits | H-P1-07 | Planes | P1 | Decisión humana | Config alineada a decisión | Medio | Props/infra |
| C8 | MFA step-up en mutaciones admin faltantes (`verificar` operación, `aceptar`/`iniciar-atencion` generales, `iniciar-revision` VIN) | Gap MFA admin | Admin | P2 | Solo mutaciones con MFA reciente | Bajo | Backend |

---

## SEGUNDO — Errores funcionales de alto impacto

| ID | Qué | Por qué | Módulo | Prioridad | Prueba de cierre | Cambia |
|----|-----|---------|--------|-----------|------------------|--------|
| F1 | Recorrido E2E 30 pasos en Samsung con cuentas ficticias | Validación indispensable | Todo | P1 | Checklist firmado PASS/FAIL real | Manual |
| F2 | Verificar push: foreground / background / killed + tap navegación | FCM≠recibido | Push | P1 | Evidencia pantalla Samsung | Manual |
| F3 | Verificar Free: 1 ACTIVO, INACTIVOS conservan historial, cupos al volver de Premium | Reglas plan | Planes/vehículos | P1 | Casos Free↔Premium sandbox | Manual+API |
| F4 | Eliminación definitiva: re-registro misma placa sin datos heredados; outbox cancelado; archivos | RF65/alias RF62 | Eliminación | P1 | Entorno desechable | Manual+DB read-only checks |
| F4b | Añadir tests automatizados RF62 (purga+outbox) y Planes (cupos Free, prueba 14d, aprobar admin) | 0 suites hoy | Tests | P1 | Suite verde en CI local | Bajo | Tests |
| F4c | Android: no persistir `pending_fcm_token` en claro / excluir `mycar_push` del backup; valorar `allowBackup=false` | Hallazgos release Android | Android | P2 | Backup no contiene token FCM | Bajo | Android |
| F5 | Coherencia alertas KM PENDIENTE/VENCIDA vs bandeja vs push | RF14/44/46 | Alertas | P1 | Caso km objetivo/+10% | Manual |
| F6 | Unificar nomenclatura RF en docs/código (mapa Excel↔alias) | H-P1-02 | Docs | P1 | Documento único de equivalencias aprobado | Docs |

---

## TERCERO — Protección de datos y privacidad

| ID | Qué | Por qué | Prioridad | Cambia |
|----|-----|---------|-----------|--------|
| D1 | Decidir política 1.0 vs borrador 1.1 (no activar solo) | RF62/65 coherencia | Humano | Docs/Android si OK |
| D2 | `allowBackup=false` o reglas de exclusión de tokens | A-07 | P2 | Android |
| D3 | Inventario retención post-borrado cuenta/vehículo + backups Neon | Minimización | P2 | Docs |
| D4 | Etiquetado inequívoco “simulación / sin cobro” en UI planes | H-P1-07 | P1 | Android |
| D5 | Contacto privacidad operativo y procedimiento ARCO académico | Ley 29733 informativa | P2 | Docs |

---

## CUARTO — Pruebas de integración y regresión

| ID | Qué | Prioridad | Nota |
|----|-----|-----------|------|
| T1 | Pipeline CI: subset surefire + unitarios Android en cada PR release | P2 | Ya hay ~115+45 tests |
| T2 | IT locales Docker/Neon desechable para RF08/14/22/23/65 | P2 | No contra prod |
| T3 | Regresión Worker: eval 00:10 + push 05:00 + keepalive */8 logs | P1 | Solo lectura logs CF |
| T4 | Medir cobertura real (JaCoCo/Android) — no afirmar % sin medida | P3 | |

---

## QUINTO — Mejoras visuales / rendimiento necesarias

| ID | Qué | Prioridad | Nota |
|----|-----|-----------|------|
| R1 | Mantener Free: keepalive + pool 8 ya en tip — validar post-deploy | P2 | Sin upgrade de pago |
| R2 | Estados vacíos / doble tap en formularios críticos | P3 | Solo bugs confirmados en E2E |
| R3 | `/error` no devolver 500 vacío | P3 | Backend |

**Fuera de alcance de este plan (salvo OK):** rediseño UI, cambio de logo, upgrade Render de pago.

---

## SEXTO — Documentación y publicación oficial

| ID | Qué | Prioridad |
|----|-----|-----------|
| P1 | Actualizar notas de Release con SHA, commits, limitaciones Free, sandbox | P1 |
| P2 | Decidir estado GitHub Release ya publicada (`draft=false`): mantener, pre-release, o retirar hasta cierre | **Humano** |
| P3 | README instalación APK + política + “sin cobros reales” | P1 |
| P4 | Congelar mapa RF oficial (Excel) + alias | P1 |
| P5 | Solo entonces: nueva APK / tag — **con autorización explícita** | Humano |

---

## Orden sugerido de ejecución (cuando autoricen)

1. C1 + F6 (baseline y nomenclatura)  
2. C3 + C4 + C5 (cierres de superficie)  
3. C2 + F1–F5 (pruebas)  
4. D1–D5 (privacidad)  
5. T* + R*  
6. P* publicación

## Criterio para cambiar el veredicto a “APTA CON PENDIENTES NO BLOQUEANTES”

- 0 P0 y 0 P1 abiertos.  
- E2E Samsung crítico PASS documentado.  
- IDOR A≠B PASS.  
- Baseline APK↔backend congelada.  
- `probar*` restringido.  
- Fotos/docs modo real confirmado.  
- Release notes honestas (Free + sandbox + académica).
