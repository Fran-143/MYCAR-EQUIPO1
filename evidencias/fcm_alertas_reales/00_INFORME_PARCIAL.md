# Informe parcial — 2026-11-25T02:12:05.8424706-05:00

## Bloqueadores push externo ahora
1. Hora Lima ~02:11 — fuera de ventana 05:00–21:59
2. MYCAR_CRON_SECRET no disponible en workspace (despacho controlado 401)
3. Cron automático Cloudflare push a las **05:00 Lima** — captura programada (evidencia 11_*)

## Ya verificado
| Control | Resultado |
|---|---|
| Sesión QA Samsung | PASS |
| Prefs RF48 ON | PASS |
| RF48 SOAT off/on API | PASS |
| Bandeja textos SOAT/MANT/KM | PASS |
| Nav bandeja→detalle SOAT→Ver SOAT | PASS |
| Licencia alta | NO EJECUTADA (exige fotoFrontal) |
| Push LICENCIA | NO APLICA (sin emisor) |
| Push FCM real por categoría | PENDIENTE cron 05:00 |
