# Checklist post-deploy (PENDIENTE hasta ejecutar)

Usar **solo** cuentas/vehículos/placas de prueba. No datos reales.

- [ ] Health `/actuator/health` UP + liveness UP  
- [ ] Registro + OTP (cuenta ficticia)  
- [ ] Login sesión 1.0.29 Samsung  
- [ ] Vehículos listado / detalle / km  
- [ ] Plan Free cupo  
- [ ] Premium sandbox  
- [ ] Prueba gratuita 14d (si aplica a cuenta nueva de prueba)  
- [ ] Admin + MFA step-up  
- [ ] Foto vehículo → persistencia tras reinicio (Supabase)  
- [ ] Documento SOAT/TIVE privado (subida + descarga firmada)  
- [ ] IDOR A≠B (dos cuentas ficticias)  
- [ ] Mantenimientos  
- [ ] Alertas + notificaciones internas  
- [ ] Push FCM en Samsung (ventana 05–21:59 Lima)  
- [ ] Eliminar **vehículo ficticio** → outbox OMITIDO / sin push fantasma  
- [ ] Re-registro de placa liberada  
- [ ] Sin regresiones UI núcleo  

Rollback si falla crítico: redeploy `48c65fa`.
