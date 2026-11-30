# Decisión 1 — Railway Hobby (presupuesto)

**Estado del todo del plan:** paquete listo para tu confirmación.  
**Código / deploy:** no iniciado.

## Propuesta fijada

| Ítem | Valor |
|------|--------|
| Proveedor | Railway |
| Plan | **Hobby** ($5 USD/mes de suscripción) |
| Servicios | 1 Web (Spring Boot Java 21) + 1 Postgres managed (~17) |
| Motivo | RF23 a las 03:15 America/Lima y futuro worker push requieren JVM **siempre encendida** |

## Coste estimado (verificable)

Fuentes: [docs.railway.com/pricing/plans](https://docs.railway.com/pricing/plans)

- Suscripción Hobby: **$5/mes** (incluye **$5** de uso)
- Uso extra: RAM ~$10/GB-mes, CPU ~$20/vCPU-mes, volumen ~$0.15/GB-mes
- Estimación académica MyCar (1 JVM 0.5–1 GB + Postgres pequeño): **~USD 5–20/mes**

## Qué se descarta como primario

- Railway Free / Render Free: sleep o RAM/crédito insuficientes → RF23 poco fiable
- Serverless scale-to-zero sin scheduler externo

## Checklist — responde en el chat

- [ ] Autorizo gastar **~5–20 USD/mes** en Railway Hobby
- [ ] Tengo (o crearé) cuenta Railway con método de pago
- [ ] Acepto dominio inicial `*.up.railway.app` (custom domain opcional después)
- [ ] Entiendo que **sin este gasto** la APK no puede depender de mi PC

## Frase sugerida al autorizar

> Autorizo Railway Hobby (~5–20 USD/mes) para MyCar según plan hosting 08NOV.
