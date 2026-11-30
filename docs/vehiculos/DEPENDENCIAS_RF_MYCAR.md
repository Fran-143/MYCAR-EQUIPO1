# DEPENDENCIAS RF MyCar — RF12–RF15

Matriz de cruces tras implementar estado operativo (RF12), principal (RF13), auditoría km (RF14) e historial km (RF15).

**Reglas de producto fijadas en esta entrega (sobre FRAN RF12_EA02):**
- Siempre debe quedar **≥1 vehículo ACTIVO**.
- No se desactiva un **principal** sin transferir el principal a otro ACTIVO (RF13) antes.

| RF actual | RF relacionado | Dependencia | Estado en código | Impacto inmediato | Ajuste futuro |
|-----------|----------------|-------------|------------------|-------------------|---------------|
| RF12 | RF13 | Principal exclusivo antes de desactivar | Servicio compartido `EstadoOperativoVehiculoService` | Gate `PRINCIPAL_REQUIERE_REEMPLAZO` | — |
| RF12 | RF08 | Cupo registrados ≠ cupo activos | RF08 usa `max_vehiculos_registrados`; RF12 FREE activos=1 | No confundir límites | Revertir V16 cupo demo |
| RF12 | C05 | ≥1 ACTIVO ⇒ 1 principal; 0 ACTIVO no aplica (bloqueado) | `ULTIMO_ACTIVO` | Inicio siempre tiene principal si hay activos | — |
| RF13 | RF09/RF10/RF50 | Listado, detalle, inicio leen `es_principal` | PUT `/principal` + refresh UI | Tras cambio refrescar | — |
| RF14 | RF15 | Misma tabla `lectura_kilometraje` | GET lecturas autorizado | Historial no crea lecturas | RF16 correcciones |
| RF14 | RF17 | Borrador mantenimiento + overlay KM | Navegación existente | Smoke CUR42 | — |
| RF14 | RF23 | No motor de alertas en RF14 MVP | Sin invocación post-COMMIT | Documentado | Integración diferida |
| RF15 | RF16 | Mostrar valor efectivo + auditoría | GET lecturas incluye última corrección | RF16 UPDATE valor_km + tabla correccion | — |
| RF16 | RF14/15/17 | Intervalo penúltima < nuevo < última; sin insert RF14 | V18 + API correcciones | No MVP RF23 | Alertas post-MVP |
| RF11 | RF12 | Editar solo ACTIVO | Sin cambio de estado en RF11 | Conservado | — |
| RF12_EA02 FRAN | Excel INT09 | Divergencia único ACTIVO | **Producto:** denegar (FRAN) | Documentado | Actualizar Excel si se congela |

Validaciones categoría 3 (solo documentadas): debounce extra en botones de detalle; rate-limit HTTP.
