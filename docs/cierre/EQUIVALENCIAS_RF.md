# Equivalencias RF — Excel maestro vs código MyCar

**Fuente oficial de códigos/nombres:** `docs/requisitos/MyCar_63_RF_AUDITADOS_PARA_CURSOR_2026-11-04 (1).xlsx` → `INDICE_63_RF`.  
**Política:** no renombrar clases de producción solo por el número; usar este mapa.

| Excel (oficial) | Nombre oficial | Alias frecuente en código/docs | Notas |
|-----------------|----------------|--------------------------------|-------|
| RF27 | Exportar historial de mantenimientos | A veces “planes” en docs viejos | Código export PDF = RF27 Excel |
| RF29 | Contratar plan Premium | “RF27 planes” coloquial | Sandbox académico |
| RF33 | Recordatorio vencimiento SOAT | Talleres a veces citados RF33–36 | Talleres oficiales = RF34–37 |
| RF34–RF37 | Talleres | `rf34` en rutas API | Conservar rutas |
| RF43 | Actualizar imagen del vehículo | Código “RF43” = **recordatorios KM** | Conflicto crítico |
| RF44 | Configurar recordatorios de kilometraje | Alias código: **RF43** | Usar Excel RF44 en docs |
| RF51–RF52 | Licencia | TIVE docs usan RF52–54 para TIVE | Drift TIVE |
| RF54–RF56 | TIVE | Docs tive: RF52–54 | Drift −2 |
| RF62 | Catálogo tipos de mantenimiento | Código “RF62” = **eliminación vehículo** | Conflicto crítico |
| RF65 | Eliminar vehículo | Alias código: **RF62** (`EliminacionVehiculo*`, V53/V54) | Comportamiento a conservar |
| RF66 | Corrección VIN | Docs/código a menudo **RF63** | |
| RF26, RF49, RF57 | Absorbidos | — | No reimplementar |

## Absorbidos

| Código | Integrado en |
|--------|----------------|
| RF26 | RF15 + RF18 |
| RF49 | RF46 |
| RF57 | RF02 (rol admin en login) |
