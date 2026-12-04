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

# Sufijos hex válidos
$Hex8 = -join ((48..57 + 97..102) | Get-Random -Count 8 | ForEach-Object { [char]$_ })
$Suffix = -join ((48..57 + 97..102) | Get-Random -Count 10 | ForEach-Object { [char]$_ })

$DbMvpTest = "mycar_mvp_test_$Suffix"
$DbCatalogo = "mycar_mvp_test_rf17_$Hex8"
$DbRf01 = "mycar_rf01_test_$Suffix"
$DbRf02 = "mycar_rf02_test_$Suffix"
$DbRf06 = "mycar_rf06_test_$Suffix"
$DbV26 = "mycar_mvp_test_v26_$Suffix"
$DbV27 = "mycar_mvp_test_v27_$Suffix"
$DbRf31 = "mycar_mvp_test_rf31_$Suffix"

foreach ($d in @("mycar_mvp", $DbMvpTest, $DbCatalogo, $DbRf01, $DbRf02, $DbRf06, $DbV26, $DbV27, $DbRf31)) {
  New-Db $d
}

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

$env:MYCAR_RF31_JDBC_URL = "jdbc:postgresql://127.0.0.1:5432/$DbRf31"

Write-Host "BD MVP test (vacía): $DbMvpTest"
Write-Host "BD catalogo: $DbCatalogo"
Write-Host "BD V26/V27 (vacías): $DbV26 / $DbV27"
Write-Host "BD Rf31 (full): $DbRf31"

function Invoke-Flyway([string]$JdbcUrl) {
  Push-Location (Join-Path $Root "backend")
  try {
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

foreach ($url in @(
  "jdbc:postgresql://127.0.0.1:5432/mycar_mvp",
  "jdbc:postgresql://127.0.0.1:5432/$DbCatalogo",
  "jdbc:postgresql://127.0.0.1:5432/$DbRf01",
  "jdbc:postgresql://127.0.0.1:5432/$DbRf02",
  "jdbc:postgresql://127.0.0.1:5432/$DbRf06",
  "jdbc:postgresql://127.0.0.1:5432/$DbRf31"
)) {
  Write-Host "Flyway migrate → $url"
  Invoke-Flyway $url
}

$empty = docker exec $Container psql -U mycar -d $DbMvpTest -Atc "SELECT count(*) FROM pg_tables WHERE schemaname='mycar'"
Write-Host "MYCAR_TEST tablas mycar=$empty (debe ser 0)"
if (($empty | Out-String).Trim() -ne "0") { throw "MYCAR_TEST no está vacía; MvpDatabaseTest fallará" }

# Seed fixtures RF55 + alerta EA08 en mycar_mvp (idempotente)
$seedUsers = @'
INSERT INTO mycar.usuario(correo,password_hash,nombre,apellido,fecha_nacimiento,
    consentimiento_privacidad_fecha_utc,consentimiento_privacidad_version,estado_cuenta,codigo_rol)
SELECT v.correo, repeat('x',60), v.nombre, 'RF', DATE '1990-01-01',
       clock_timestamp(), '1.0', v.estado, v.rol
FROM (VALUES
  ('rf.activa@mycar.test','Activa','ACTIVA','USUARIO'),
  ('rf.suspendida@mycar.test','Suspendida','SUSPENDIDA','USUARIO'),
  ('rf.bloq.login@mycar.test','BloqLogin','ACTIVA','USUARIO'),
  ('rf.bloq.recup@mycar.test','BloqRecup','ACTIVA','USUARIO'),
  ('rf.bloq.admin@mycar.test','BloqAdmin','BLOQUEADA','USUARIO'),
  ('rf.pendiente@mycar.test','Pendiente','PENDIENTE_ELIMINACION','USUARIO'),
  ('rf.eliminada@mycar.test','Eliminada','ELIMINADA','USUARIO'),
  ('rf.admin@mycar.test','Admin','ACTIVA','ADMIN')
) AS v(correo,nombre,estado,rol)
WHERE NOT EXISTS (SELECT 1 FROM mycar.usuario u WHERE lower(u.correo)=lower(v.correo));
'@
$seedUsers | docker exec -i $Container psql -U mycar -d mycar_mvp | Out-Host
Get-Content (Join-Path $Root "scripts\seed_cuentas_rf_v35.sql") -Raw | docker exec -i $Container psql -U mycar -d mycar_mvp | Out-Host
$seedEa08 = @'
DO $$
DECLARE u bigint; v bigint; n int;
  placa text := 'EAB' || lpad((floor(random()*1000))::int::text, 3, '0');
BEGIN
  SELECT count(*) INTO n FROM mycar.alerta a
   WHERE a.estado IN ('PROGRAMADA','PROXIMA','PENDIENTE','VENCIDA')
     AND coalesce(a.categoria,'MANTENIMIENTO') = 'MANTENIMIENTO';
  IF n > 0 THEN RAISE NOTICE 'ea08 seed skip n=%', n; RETURN; END IF;
  INSERT INTO mycar.usuario(correo,password_hash,nombre,apellido,fecha_nacimiento,
      consentimiento_privacidad_fecha_utc,consentimiento_privacidad_version,estado_cuenta)
  VALUES ('ea08_seed_' || to_hex((extract(epoch from clock_timestamp())*1000)::bigint) || '@test.local',
          repeat('x',60), 'EA08', 'Seed',
          (clock_timestamp() AT TIME ZONE 'America/Lima')::date - interval '30 years',
          clock_timestamp(), '1.0', 'ACTIVA') RETURNING id_usuario INTO u;
  INSERT INTO mycar.vehiculo(id_usuario,placa,marca,modelo,uso_vehiculo_codigo,anio_fabricacion,color,
      id_tipo_motor,id_combustible)
  VALUES (u, placa, 'Toyota','Yaris','PARTICULAR',2018,'Azul',
      (SELECT id_tipo_motor FROM mycar.tipo_motor WHERE codigo='COMBUSTION'),
      (SELECT id_combustible FROM mycar.combustible WHERE codigo='GASOLINA'))
  RETURNING id_vehiculo INTO v;
  INSERT INTO mycar.alerta(id_vehiculo,id_tipo_mantenimiento,categoria,criterio,origen_calculo,
      unidad_tiempo,cantidad_tiempo,fecha_base,fecha_objetivo,estado,firma_equivalencia)
  SELECT v, id_tipo_mantenimiento, 'MANTENIMIENTO', 'POR_TIEMPO', 'DESDE_HOY',
         'SEMANAS', 8,
         (clock_timestamp() AT TIME ZONE 'America/Lima')::date,
         (clock_timestamp() AT TIME ZONE 'America/Lima')::date + 56,
         'PROGRAMADA', repeat('e',64)
  FROM mycar.tipo_mantenimiento WHERE codigo='MANTENIMIENTO_GENERAL';
END $$;
'@
$seedEa08 | docker exec -i $Container psql -U mycar -d mycar_mvp | Out-Host

$code = 1
Push-Location (Join-Path $Root "backend")
try {
  $pool = @(
    "-Dspring.datasource.hikari.maximum-pool-size=4",
    "-Dspring.datasource.hikari.minimum-idle=0",
    "-Dspring.datasource.hikari.connection-timeout=60000",
    "-Dspring.test.context.cache.maxSize=12"
  )

  Write-Host "Fase 1: MvpDatabaseTest..."
  Remove-Item -Recurse -Force "target\surefire-reports" -ErrorAction SilentlyContinue
  mvn -B test "-Dtest=MvpDatabaseTest" "-Dmycar.db.tests=true" @pool
  if ($LASTEXITCODE -ne 0) { throw "Fase 1 MvpDatabaseTest falló" }
  New-Item -ItemType Directory -Force -Path "target\surefire-reports-phase1" | Out-Null
  Copy-Item "target\surefire-reports\*" "target\surefire-reports-phase1\" -Force

  Write-Host "Fase V27: V27IsolatedMigrationTest (BD vacía)..."
  Remove-Item -Recurse -Force "target\surefire-reports" -ErrorAction SilentlyContinue
  mvn -B test "-Dtest=V27IsolatedMigrationTest" "-Dmycar.db.tests=true" @pool
  if ($LASTEXITCODE -ne 0) { throw "Fase V27 falló" }
  New-Item -ItemType Directory -Force -Path "target\surefire-reports-phase-v27" | Out-Null
  Copy-Item "target\surefire-reports\*" "target\surefire-reports-phase-v27\" -Force

  Write-Host "Fase Rf31: sobre BD FULL..."
  $prevV27 = $env:MYCAR_V27_JDBC_URL
  $env:MYCAR_V27_JDBC_URL = $env:MYCAR_RF31_JDBC_URL
  Remove-Item -Recurse -Force "target\surefire-reports" -ErrorAction SilentlyContinue
  mvn -B test "-Dtest=Rf31Ea13RenovacionRollbackIT" @pool
  $rf31 = $LASTEXITCODE
  $env:MYCAR_V27_JDBC_URL = $prevV27
  if ($rf31 -ne 0) { throw "Fase Rf31 falló" }
  New-Item -ItemType Directory -Force -Path "target\surefire-reports-phase-rf31" | Out-Null
  Copy-Item "target\surefire-reports\*" "target\surefire-reports-phase-rf31\" -Force

  Write-Host "Fase 2: suite integral..."
  Remove-Item -Recurse -Force "target\surefire-reports" -ErrorAction SilentlyContinue
  mvn -B test `
    "-Dtest=!MvpDatabaseTest,!V27IsolatedMigrationTest,!Rf31Ea13RenovacionRollbackIT" `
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
    @pool
  $code = $LASTEXITCODE
  foreach ($d in @("phase1","phase-v27","phase-rf31")) {
    Copy-Item "target\surefire-reports-$d\*" "target\surefire-reports\" -Force -ErrorAction SilentlyContinue
  }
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
