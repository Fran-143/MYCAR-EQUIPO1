# Ejecuta la suite backend con PostgreSQL local aislado (contenedor Compose/Docker).
# NO usa Neon de producción. Costo $0.
$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$Container = $env:MYCAR_PG_CONTAINER
if (-not $Container) {
  $Container = (docker ps --filter "ancestor=postgres:17" --format "{{.Names}}" | Select-Object -First 1)
}
if (-not $Container) {
  $Container = (docker ps --filter "ancestor=postgres:17-alpine" --format "{{.Names}}" | Select-Object -First 1)
}
if (-not $Container) { throw "No hay contenedor postgres:17 en ejecución." }

Write-Host "Usando contenedor: $Container"

function New-Db([string]$name) {
  $exists = docker exec $Container psql -U mycar -d postgres -tc "SELECT 1 FROM pg_database WHERE datname='$name'"
  if (($exists | Out-String) -notmatch "1") {
    docker exec $Container psql -U mycar -d postgres -c "CREATE DATABASE $name OWNER mycar;" | Out-Host
  }
}

# Sufijos hex de 8 chars (exigidos por varios regex de IT)
$Hex8 = -join ((48..57 + 97..102) | Get-Random -Count 8 | ForEach-Object { [char]$_ })
$Suffix = -join ((48..57 + 97..102) | Get-Random -Count 10 | ForEach-Object { [char]$_ })

$DbMvpTest = "mycar_mvp_test_cierre$Suffix"
$DbCatalogo = "mycar_mvp_test_rf17_$Hex8"   # satisface rf17/18/20/21/34
$DbRf01 = "mycar_rf01_test_$Suffix"
$DbRf02 = "mycar_rf02_test_$Suffix"
$DbRf06 = "mycar_rf06_test_$Suffix"
$DbV26 = "mycar_mvp_test_v26$Suffix"
$DbV27 = "mycar_mvp_test_v27$Suffix"

foreach ($d in @("mycar_mvp", $DbMvpTest, $DbCatalogo, $DbRf01, $DbRf02, $DbRf06, $DbV26, $DbV27)) {
  New-Db $d
}

# Signing key 32 bytes base64 (fixture, no secreto de producción)
$SigningKey = [Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 } | ForEach-Object { [byte]$_ }))

$env:POSTGRES_USER = "mycar"
$env:POSTGRES_PASSWORD = "root"
$env:SPRING_DATASOURCE_URL = "jdbc:postgresql://127.0.0.1:5432/mycar_mvp"
$env:SPRING_DATASOURCE_USERNAME = "mycar"
$env:SPRING_DATASOURCE_PASSWORD = "root"
$env:MYCAR_SEGURIDAD_EXIGIR_DATASOURCE_LOCAL = "true"

$env:MYCAR_TEST_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/$DbMvpTest"
$env:MYCAR_TEST_USER = "mycar"
$env:MYCAR_TEST_PASSWORD = "root"

$env:MYCAR_CATALOGO_TEST_URL = "jdbc:postgresql://127.0.0.1:5432/$DbCatalogo"
$env:MYCAR_CATALOGO_TEST_USER = "mycar"
$env:MYCAR_CATALOGO_TEST_PASSWORD = "root"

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

$env:MYCAR_SESION_TEST_SIGNING_KEY = $SigningKey

$env:MYCAR_V26_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/$DbV26"
$env:MYCAR_V26_USER = "mycar"
$env:MYCAR_V26_PASSWORD = "root"

$env:MYCAR_V27_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/$DbV27"
$env:MYCAR_V27_USER = "mycar"
$env:MYCAR_V27_PASSWORD = "root"

Write-Host "BD MVP test: $DbMvpTest"
Write-Host "BD catalogo: $DbCatalogo"
Write-Host "BD V26/V27: $DbV26 / $DbV27"

function Invoke-Flyway([string]$JdbcUrl) {
  Push-Location (Join-Path $Root "backend")
  try {
    # filesystem: evita no-op cuando target/classes aún no tiene db/mvp
    mvn -B -DskipTests flyway:migrate `
      "-Dflyway.url=$JdbcUrl" `
      "-Dflyway.user=mycar" `
      "-Dflyway.password=root" `
      "-Dflyway.locations=filesystem:src/main/resources/db/mvp" 2>&1 | Select-Object -Last 12
    if ($LASTEXITCODE -ne 0) { throw "Flyway migrate falló para $JdbcUrl" }
  } finally {
    Pop-Location
  }
}

# Migrar solo BD que NO deben quedar vacías.
# MYCAR_TEST ($DbMvpTest) se deja vacía: MvpDatabaseTest exige 0 tablas mycar y migra ella misma.
# V26/V27 se dejan vacías: migran con target parcial.
foreach ($url in @(
  "jdbc:postgresql://127.0.0.1:5432/mycar_mvp",
  "jdbc:postgresql://127.0.0.1:5432/$DbCatalogo",
  "jdbc:postgresql://127.0.0.1:5432/$DbRf01",
  "jdbc:postgresql://127.0.0.1:5432/$DbRf02",
  "jdbc:postgresql://127.0.0.1:5432/$DbRf06"
)) {
  Write-Host "Flyway migrate → $url"
  Invoke-Flyway $url
}

$empty = docker exec $Container psql -U mycar -d $DbMvpTest -Atc "SELECT count(*) FROM pg_tables WHERE schemaname='mycar'"
Write-Host "MYCAR_TEST tablas mycar=$empty (debe ser 0)"
if (($empty | Out-String).Trim() -ne "0") { throw "MYCAR_TEST no está vacía; MvpDatabaseTest fallará" }

Push-Location (Join-Path $Root "backend")
try {
  Write-Host "Fase 1: MvpDatabaseTest (migra MYCAR_TEST)..."
  Remove-Item -Recurse -Force "target\surefire-reports" -ErrorAction SilentlyContinue
  mvn -B test "-Dtest=MvpDatabaseTest" `
    "-Dmycar.db.tests=true" `
    "-Dspring.datasource.hikari.maximum-pool-size=4" `
    "-Dspring.datasource.hikari.minimum-idle=0" `
    "-Dspring.datasource.hikari.connection-timeout=60000" `
    "-Dspring.test.context.cache.maxSize=12"
  if ($LASTEXITCODE -ne 0) { throw "Fase 1 MvpDatabaseTest falló" }
  New-Item -ItemType Directory -Force -Path "target\surefire-reports-phase1" | Out-Null
  Copy-Item "target\surefire-reports\*" "target\surefire-reports-phase1\" -Force

  Write-Host "Fase 2: suite integral sin re-ejecutar MvpDatabaseTest..."
  Remove-Item -Recurse -Force "target\surefire-reports" -ErrorAction SilentlyContinue
  mvn -B test `
    "-Dtest=!MvpDatabaseTest" `
    "-Dmycar.rf08.tests=true" `
    "-Dmycar.rf18.tests=true" `
    "-Dmycar.rf21.tests=true" `
    "-Dmycar.rf24.ea08.local=true" `
    "-Dmycar.rf34.tests=true" `
    "-Dmycar.db.tests=true" `
    "-Dmycar.catalogo.tests=true" `
    "-Dmycar.sesion.vehiculos.tests=true" `
    "-Dmycar.cuentas.rf.tests=true" `
    "-Dspring.datasource.url=jdbc:postgresql://127.0.0.1:5432/mycar_mvp" `
    "-Dspring.datasource.username=mycar" `
    "-Dspring.datasource.password=root" `
    "-Dspring.datasource.hikari.maximum-pool-size=4" `
    "-Dspring.datasource.hikari.minimum-idle=0" `
    "-Dspring.datasource.hikari.connection-timeout=60000" `
    "-Dspring.test.context.cache.maxSize=12"
  $code = $LASTEXITCODE
  Copy-Item "target\surefire-reports-phase1\*" "target\surefire-reports\" -Force -ErrorAction SilentlyContinue
} finally {
  Pop-Location
}

$tests=0;$fail=0;$err=0;$skip=0
Get-ChildItem (Join-Path $Root "backend\target\surefire-reports\TEST-*.xml") -ErrorAction SilentlyContinue | ForEach-Object {
  [xml]$x = Get-Content $_.FullName
  $tests += [int]$x.testsuite.tests
  $fail += [int]$x.testsuite.failures
  $err += [int]$x.testsuite.errors
  $skip += [int]$x.testsuite.skipped
}
$summary = "RESULTADO tests=$tests failures=$fail errors=$err skipped=$skip exit=$code"
$summary | Tee-Object -FilePath (Join-Path $Root "docs\auditoria\_backend_pg_integration.txt")
Write-Host $summary
exit $code
