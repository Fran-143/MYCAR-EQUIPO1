# Ejecuta la suite backend con PostgreSQL local aislado (contenedor Compose/Docker).
# NO usa Neon de producción. Costo $0.
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$Container = $env:MYCAR_PG_CONTAINER
if (-not $Container) {
  $Container = (docker ps --filter "ancestor=postgres:17" --format "{{.Names}}" | Select-Object -First 1)
}
if (-not $Container) { throw "No hay contenedor postgres:17 en ejecución." }

Write-Host "Usando contenedor: $Container"

function New-Db([string]$name) {
  docker exec $Container psql -U mycar -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='$name'" | ForEach-Object { $_.Trim() } | Out-Null
  $exists = docker exec $Container psql -U mycar -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='$name'"
  if (($exists | Out-String) -notmatch "1") {
    docker exec $Container psql -U mycar -d postgres -c "CREATE DATABASE $name OWNER mycar;"
  }
}

$suffix = -join ((48..57 + 97..102) | Get-Random -Count 10 | ForEach-Object { [char]$_ })
$DbMvpTest = "mycar_mvp_test_cierre$suffix"
$DbRf01 = "mycar_rf01_test_$suffix"
$DbRf02 = "mycar_rf02_test_$suffix"
$DbRf06 = "mycar_rf06_test_$suffix"
$DbV26 = "mycar_v26_ci_$suffix"  # URL pattern for V26 may differ
$DbV27 = "mycar_v27_ci_$suffix"

foreach ($d in @("mycar_mvp", $DbMvpTest, $DbRf01, $DbRf02, $DbRf06)) { New-Db $d }

# Signing key 32 bytes base64 (fixture, no secreto de producción)
$SigningKey = [Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 } | ForEach-Object { [byte]$_ }))

$env:POSTGRES_USER = "mycar"
$env:POSTGRES_PASSWORD = "root"
$env:SPRING_DATASOURCE_URL = "jdbc:postgresql://127.0.0.1:5432/mycar_mvp"
$env:SPRING_DATASOURCE_USERNAME = "mycar"
$env:SPRING_DATASOURCE_PASSWORD = "root"
$env:MYCAR_TEST_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/$DbMvpTest"
$env:MYCAR_TEST_USER = "mycar"
$env:MYCAR_TEST_PASSWORD = "root"
$env:MYCAR_RF01_TEST_URL = "jdbc:postgresql://127.0.0.1:5432/$DbRf01"
$env:MYCAR_RF01_TEST_USER = "mycar"
$env:MYCAR_RF01_TEST_PASSWORD = "root"
$env:MYCAR_RF02_TEST_URL = "jdbc:postgresql://127.0.0.1:5432/$DbRf02"
$env:MYCAR_RF02_TEST_USER = "mycar"
$env:MYCAR_RF02_TEST_PASSWORD = "root"
$env:MYCAR_RF02_TEST_SIGNING_KEY = $SigningKey
$env:MYCAR_RF06_TEST_URL = "jdbc:postgresql://127.0.0.1:5432/$DbRf06"
$env:MYCAR_RF06_TEST_USER = "mycar"
$env:MYCAR_RF06_TEST_PASSWORD = "root"
$env:MYCAR_RF06_TEST_SIGNING_KEY = $SigningKey
$env:MYCAR_V26_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/$DbMvpTest"
$env:MYCAR_V27_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/$DbMvpTest"

Write-Host "BD desechable MVP test: $DbMvpTest"
Write-Host "Aplicando Flyway a mycar_mvp y $DbMvpTest ..."

Push-Location (Join-Path $Root "backend")
try {
  # Migrar mycar_mvp (gate LocalPostgres + CuentasRf)
  mvn -q -DskipTests flyway:migrate `
    "-Dflyway.url=jdbc:postgresql://127.0.0.1:5432/mycar_mvp" `
    "-Dflyway.user=mycar" `
    "-Dflyway.password=root" 2>&1 | Select-Object -Last 15

  # Migrar BD desechable vía Spring Boot test bootstrap: usar flyway maven si plugin existe
  $flywayOk = $true
  try {
    mvn -q -DskipTests flyway:migrate `
      "-Dflyway.url=jdbc:postgresql://127.0.0.1:5432/$DbMvpTest" `
      "-Dflyway.user=mycar" `
      "-Dflyway.password=root" 2>&1 | Select-Object -Last 20
  } catch {
    $flywayOk = $false
    Write-Host "Flyway plugin migrate falló; se usará spring.flyway en tests SpringBoot."
  }

  Write-Host "Ejecutando mvn test con flags de integración..."
  mvn -B test `
    "-Dmycar.rf08.tests=true" `
    "-Dmycar.rf18.tests=true" `
    "-Dmycar.rf21.tests=true" `
    "-Dmycar.rf24.ea08.local=true" `
    "-Dmycar.rf34.tests=true" `
    "-Dmycar.db.tests=true" `
    "-Dmycar.catalogo.tests=true" `
    "-Dmycar.sesion.vehiculos.tests=true" `
    "-Dspring.datasource.url=jdbc:postgresql://127.0.0.1:5432/mycar_mvp" `
    "-Dspring.datasource.username=mycar" `
    "-Dspring.datasource.password=root"
  $code = $LASTEXITCODE
} finally {
  Pop-Location
}

# Resumen surefire
$tests=0;$fail=0;$err=0;$skip=0
Get-ChildItem (Join-Path $Root "backend\target\surefire-reports\TEST-*.xml") -ErrorAction SilentlyContinue | ForEach-Object {
  [xml]$x = Get-Content $_.FullName
  $tests += [int]$x.testsuite.tests
  $fail += [int]$x.testsuite.failures
  $err += [int]$x.testsuite.errors
  $skip += [int]$x.testsuite.skipped
}
"RESULTADO tests=$tests failures=$fail errors=$err skipped=$skip exit=$code" | Tee-Object -FilePath (Join-Path $Root "docs\auditoria\_backend_pg_integration.txt")
exit $code
