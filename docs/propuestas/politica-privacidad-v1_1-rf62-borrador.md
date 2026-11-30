# Propuesta documental — Política de Privacidad MyCar v1.1 (borrador)

**Estado:** BORRADOR — no aprobada automáticamente.  
**Motivo:** coherencia con RF62 (eliminación definitiva operativa de vehículos).  
**Base:** Política de Privacidad académica v1.0 (`android/app/src/main/res/raw/mycar_privacy_1_0.txt`).

## Contradicción identificada (v1.0 §13.4)

La v1.0 afirma que la aplicación contempla **eliminación lógica** de vehículos y que puede **conservar registros históricos y documentos vinculados**.

A partir de la implementación RF62 en MyCar 1.0.3+, la confirmación «Eliminar definitivamente» **suprime datos operativos** del vehículo en MyCar (mantenimientos, kilometraje, SOAT/TIVE declarados, alertas/notificaciones asociadas y referencias a fotografías/documentos privados), y **libera placa/VIN** para un nuevo registro vigente. No basta con marcar el vehículo como inactivo.

## Texto propuesto para sustituir §13.4 (v1.1)

```
13.4. Eliminación definitiva de vehículos

El titular puede solicitar la eliminación definitiva de un vehículo desde Mis vehículos.

Tras la confirmación expresa, MyCar suprime la información operativa asociada a ese vehículo
en la medida en que corresponda a datos almacenados por la aplicación (por ejemplo,
mantenimientos, lecturas de kilometraje, SOAT y TIVE declarados, alertas y notificaciones
vinculadas, y referencias a fotografías o documentos privados del vehículo).

Esta operación no modifica registros oficiales externos de aseguradoras, entidades de
transporte u otros terceros.

Pueden conservarse registros mínimos de auditoría (por ejemplo, evidencia de la operación
y una referencia a la placa) y expedientes de soporte desvinculados del vehículo, cuando
exista una obligación o justificación legítima de conservación.

La eliminación de objetos en almacenamiento externo se gestiona de forma controlada;
si un proveedor externo no responde, puede quedar un reintento pendiente. No se afirma
la destrucción inmediata de todos los respaldos técnicos.

La eliminación definitiva de un vehículo no sustituye una solicitud de eliminación de
cuenta ni la supresión integral de datos personales del titular.
```

## Alcance de esta propuesta

- No cambia el texto embebido en la APK hasta aprobación académica/producto.
- No altera validaciones de consentimiento de registro.
- No declara destrucción instantánea de respaldos sin evidencia técnica.
