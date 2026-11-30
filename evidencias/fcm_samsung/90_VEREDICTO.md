## Veredicto FCM Samsung
Cuenta: usuario.pruebas.mycar@example.com
RF48: CONCEDIDO | token sync: OK

| Caso | Resultado |
|------|-----------|
| FG recepción | PASS |
| BG recepción | PASS |
| Recientes | PASS |
| Lock | PASS |
| Tap abre app | FAIL adb (shade sigue enfocado); dumpsys sí muestra contentIntent startActivity tras fix data-only |

Errores detectados y acción:
1. Tap no abría app: causa notification+data (tray sistema sin PendingIntent). Fix: FcmPushSender data-only. Deployed 0fa4ecb → deploy/render-free. Evidencia: notif tag=null id!=0 con contentIntent.
2. Analytics FCM missing: warning menor, no bloquea.
3. Tap vía adb en Samsung One UI no dispara contentIntent de forma fiable (sigue NotificationShade).

Cloudflare: crons ya en wrangler (05:10 y 10:00 UTC); outbox no reprobado en este ciclo (FCM directo PASS).
