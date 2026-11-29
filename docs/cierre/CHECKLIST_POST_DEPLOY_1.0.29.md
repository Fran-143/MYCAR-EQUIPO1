# Checklist post-deploy (PENDIENTE hasta ejecutar)

Usar **solo** cuentas/vehículos/placas de prueba. No datos reales.  
Deploy esperado: `integracion/hardening-p1-sobre-render-free` @ `7f0bc9ef0d8edae6aafd27af4104a0268b3d6682`.  
Buckets PRIVATE ya verificados en Dashboard; esta lista cubre **E2E** (persistencia, etc.).

## API / salud
- [ ] `GET /actuator/health` → UP  
- [ ] `GET /actuator/health/liveness` → UP  

## Cuenta
- [ ] Registro **con OTP** (`/registro/verificacion/*`, no POST directo 410)  
- [ ] Login Samsung 1.0.29 (sesión conservada o cuenta ficticia)  
- [ ] Recuperación (si se prueba: solo cuenta ficticia)  

## Planes
- [ ] Free cupo  
- [ ] Premium sandbox académico  
- [ ] Prueba gratuita 14d (cuenta nueva de prueba)  
- [ ] Aprobación admin + **MFA step-up**  

## Datos / storage
- [ ] Foto vehículo/perfil → subir → reiniciar app → **persiste** (Supabase)  
- [ ] Documento SOAT/TIVE privado: subida + descarga firmada  
- [ ] IDOR A≠B (dos cuentas ficticias; sin datos reales)  

## Operación vehículo
- [ ] Listado / detalle / km  
- [ ] Mantenimientos  
- [ ] Alertas  
- [ ] Notificaciones internas  
- [ ] Push FCM Samsung (ventana Lima 05–21:59)  
- [ ] Eliminar **vehículo ficticio** → sin push fantasma (outbox OMITIDO)  
- [ ] Re-registro de placa liberada  

## Cierre
- [ ] Sin regresiones UI núcleo  
- [ ] Si falla crítico → rollback `48c65fadc016736d882fb770648510d0f19d11cf`  
