# Test KM → VENCIDA → push (2026-11-25T02:30:47.8192721-05:00)
Lima: ~02:30 (fuera de ventana 05:00–21:59)
Vehículo QAA101 id=13
1. Alta alerta POR_KILOMETRAJE id=55 objetivo=45500 estado=PROGRAMADA
2. Lectura km 45000 → 45560
3. Estado alerta → VENCIDA (OK)
4. Shade Samsung: sin push de mantenimiento (OK según ventana nocturna)
Conclusión: el vencimiento por km SÍ se calcula; el push inmediato NO sale de noche.
De día (05:00–21:59) con RF48 mant ON debería salir.
