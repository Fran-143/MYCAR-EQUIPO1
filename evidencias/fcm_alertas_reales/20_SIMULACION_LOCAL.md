# Simulación local — RF23 recordatorios (reloj inyectado + FCM mock)

**Ejecución:** 2026-11-25T02:32 Lima  
**Script:** `MyCarEquipo1-deploy-fcm-v63/scripts/rf23_recordatorios_aislados.ps1`  
**Log:** `20_rf23_local_sim_FINAL.txt`

## Resultado: PASS

| Check | Estado |
|---|---|
| Alertas elegibles → eventos | PASS |
| Outbox recibe | PASS |
| Worker selecciona pendientes | PASS |
| RF48 respetado | PASS (`omitidosRf48=0` con prefs ON) |
| Categoría / destinatario ensayo | PASS |
| Sin duplicados mismo día | PASS |
| Reintento worker sin reenvío indebido | PASS (`push2 enviados=0`) |
| Recordatorio tras rebobinar 3d | PASS |
| FCM real | **NO** (sender simulado) |

No declara recepción Samsung.
