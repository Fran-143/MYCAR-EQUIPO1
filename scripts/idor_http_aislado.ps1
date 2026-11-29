# IDOR HTTP A≠B — entorno AISLADO únicamente.
# Requiere PostgreSQL desechable + backend local.
# NO ejecutar contra Render producción sin autorización explícita.
#
# Uso:
#   $env:MYCAR_TEST_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/mycar_mvp_test_xxx"
#   $env:MYCAR_TEST_USER = "..."
#   $env:MYCAR_TEST_PASSWORD = "..."
#   $env:MYCAR_SESION_TEST_SIGNING_KEY = "..."
#   cd backend
#   mvn -Dtest=SesionVehiculosIntegrationTest -Dmycar.sesion.vehiculos.tests=true test
#
# Extensión recomendada: añadir MockMvc A≠B para /soat /tive /fotos /alertas /notificaciones
# reutilizando el patrón de SesionVehiculosIntegrationTest (dos cuentas fixture).

Write-Host "Este script documenta el procedimiento. Ejecutar Maven con JDBC desechable, no Render."
exit 0
