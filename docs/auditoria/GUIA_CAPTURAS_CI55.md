# Guía de capturas — CI #55 y corrección (5.6 / Anexo)

| Código | Archivo sugerido | Qué demuestra | Dónde abrir | Prioridad |
|--------|------------------|---------------|-------------|-----------|
| CAP-CI55-01 | CAP-CI55-01_run55_rojo.png | Run #55 fallido 900/1f/2e | https://github.com/Fran-143/MYCAR-EQUIPO1/actions/runs/47009983904 | Obligatoria |
| CAP-CI55-02 | CAP-CI55-02_anotaciones.png | Tres XML Surefire en Annotations | Misma página, sección Annotations | Obligatoria |
| CAP-CI55-03 | CAP-CI55-03_txt_rojo_V26.png | Stack `Fecha de mantenimiento no puede ser futura` | `docs/auditoria/ci55_rojo/backend.db.V26IsolatedMigrationTest.txt` | Obligatoria |
| CAP-CI55-04 | CAP-CI55-04_txt_rojo_RF34.png | Mismo error en Rf34 | `docs/auditoria/ci55_rojo/backend.talleres.dao.Rf34TalleresPostgresTest.txt` | Obligatoria |
| CAP-CI55-05 | CAP-CI55-05_txt_rojo_EA08.png | assertNotNull alerta | `docs/auditoria/ci55_rojo/backend.alertas.service.AnularAlertaEa08LocalIT.txt` | Obligatoria |
| CAP-CI55-06 | CAP-CI55-06_verde_local.png | BUILD SUCCESS Tests run: 4 | `docs/auditoria/ci55_verde/ci55_verde_focalizado.txt` o surefire TXT verde | Obligatoria |
| CAP-CI55-07 | CAP-CI55-07_nuevo_CI.png | Nueva ejecución Actions post-fix | Actions tras push | Obligatoria |
| CAP-CI55-08 | CAP-CI55-08_android_ok.png | Job Android success | Run Actions | Complementaria |

Ocultar: passwords JDBC, tokens, datos personales. Las evidencias XML del paquete tienen passwords redactados.
