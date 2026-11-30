# Pipeline completo DESECHABLE: dump -> validar -> cifrar (age u openssl) -> descifrar -> restaurar.
# NO usa Neon. Prueba el flujo del workflow sin datos reales.
param(
    [string]$EvidenceDir = "",
    [string]$AgeRecipient = "",
    [string]$AgeIdentity = ""
)
$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
if (-not $EvidenceDir) { $EvidenceDir = Join-Path $env:LOCALAPPDATA "MyCar\ops-evidence" }
New-Item -ItemType Directory -Force -Path $EvidenceDir | Out-Null
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$work = Join-Path $env:TEMP "mycar-backup-pipeline-$stamp"
New-Item -ItemType Directory -Force -Path $work | Out-Null
$log = Join-Path $EvidenceDir "pipeline_cifrado_$stamp.log"
function Log($m) { $l="$(Get-Date -Format o) $m"; Add-Content $log $l; Write-Host $m }

$srcContainer = "mycar-pipe-src"
$dstContainer = "mycar-pipe-dst"
$portSrc = 55433
$portDst = 55434
$fixture = Join-Path $raiz "scripts\ops\fixtures\restore_drill_minimo.sql"
if (!(Test-Path $fixture)) { throw "Falta fixture $fixture" }

try {
    Log "INICIO pipeline desechable"
    $prev = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    docker rm -f $srcContainer 2>&1 | Out-Null
    docker rm -f $dstContainer 2>&1 | Out-Null
    $ErrorActionPreference = $prev
    docker run -d --name $srcContainer -e POSTGRES_PASSWORD=pipe -e POSTGRES_USER=mycar -e POSTGRES_DB=mycar_src -p "${portSrc}:5432" postgres:16-alpine | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "docker run src falló" }
    docker run -d --name $dstContainer -e POSTGRES_PASSWORD=pipe -e POSTGRES_USER=mycar -e POSTGRES_DB=mycar_dst -p "${portDst}:5432" postgres:16-alpine | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "docker run dst falló" }
    for ($i=1; $i -le 40; $i++) {
        Start-Sleep -Seconds 2
        docker exec $srcContainer pg_isready -U mycar -d mycar_src 2>$null | Out-Null
        $a = $LASTEXITCODE
        docker exec $dstContainer pg_isready -U mycar -d mycar_dst 2>$null | Out-Null
        $b = $LASTEXITCODE
        if ($a -eq 0 -and $b -eq 0) { break }
    }
    docker cp $fixture "${srcContainer}:/tmp/fixture.sql" | Out-Null
    docker exec -e PGPASSWORD=pipe $srcContainer psql -U mycar -d mycar_src -v ON_ERROR_STOP=1 -f /tmp/fixture.sql | Out-Null
    Log "Fixture cargado en origen"

    $dump = Join-Path $work "dump.sql"
    docker exec -e PGPASSWORD=pipe $srcContainer `
        pg_dump -U mycar -d mycar_src --schema=mycar --no-owner --no-privileges -f /tmp/dump.sql
    docker cp "${srcContainer}:/tmp/dump.sql" $dump | Out-Null
    $bytes = (Get-Item $dump).Length
    if ($bytes -lt 50) { throw "Dump demasiado pequeño: $bytes" }
    Log "DUMP_OK bytes=$bytes"

    $enc = Join-Path $work "dump.sql.enc"
    $dec = Join-Path $work "dump.restored.sql"
    $mode = "openssl-aes-session"
    if ($AgeRecipient -and (Get-Command age -ErrorAction SilentlyContinue)) {
        $ageOut = Join-Path $work "dump.sql.age"
        & age -r $AgeRecipient -o $ageOut $dump
        if ($LASTEXITCODE -ne 0) { throw "age encrypt falló" }
        if ($AgeIdentity) {
            & age -d -i $AgeIdentity -o $dec $ageOut
            if ($LASTEXITCODE -ne 0) { throw "age decrypt falló" }
            $mode = "age"
        } else {
            Copy-Item $dump $dec
            $mode = "age-encrypt-only"
            Log "age cifrado OK; restore usa copia clara solo en lab (sin identity)"
        }
    } else {
        # Lab local: AES-256-CBC con clave de sesión efímera (no es el esquema de Actions)
        $key = -join ((1..32) | ForEach-Object { '{0:X2}' -f (Get-Random -Max 256) })
        $keyFile = Join-Path $work "session.key"
        Set-Content -Path $keyFile -Value $key -NoNewline
        & openssl enc -aes-256-cbc -pbkdf2 -salt -in $dump -out $enc -pass "file:$keyFile"
        if ($LASTEXITCODE -ne 0) { throw "openssl encrypt falló" }
        & openssl enc -d -aes-256-cbc -pbkdf2 -in $enc -out $dec -pass "file:$keyFile"
        if ($LASTEXITCODE -ne 0) { throw "openssl decrypt falló" }
        Remove-Item $keyFile -Force
        Log "Usado openssl (age no instalado). Solo lab local; Actions usará age."
    }
    if (!(Test-Path $dec)) { throw "No hay archivo descifrado" }
    Log "CRYPTO_OK mode=$mode"

    docker cp $dec "${dstContainer}:/tmp/restore.sql" | Out-Null
    $ErrorActionPreference = "Continue"
    docker exec -e PGPASSWORD=pipe $dstContainer psql -U mycar -d mycar_dst -c "DROP SCHEMA IF EXISTS mycar CASCADE;" 2>&1 | Out-Null
    $ErrorActionPreference = "Stop"
    docker exec -e PGPASSWORD=pipe $dstContainer psql -U mycar -d mycar_dst -v ON_ERROR_STOP=1 -f /tmp/restore.sql
    if ($LASTEXITCODE -ne 0) { throw "psql restore falló código $LASTEXITCODE" }
    $n = docker exec -e PGPASSWORD=pipe $dstContainer psql -U mycar -d mycar_dst -tAc "SELECT COUNT(*) FROM mycar.restore_drill_marker;"
    $n = (($n | Out-String) -replace '[^0-9]','').Trim()
    if ($n -ne "1") { throw "Restore verification failed count=$n" }
    Log "RESTORE_OK rows=$n"

    $summary = @{
        stamp = $stamp
        ok = $true
        mode = $mode
        dump_bytes = $bytes
        note = "Sintético/desechable — NO es backup real de Neon"
        log = $log
    } | ConvertTo-Json
    $out = Join-Path $EvidenceDir "pipeline_cifrado_$stamp.json"
    Set-Content $out $summary -Encoding utf8
    Log "FIN ok=True evidence=$out"
} finally {
    $ErrorActionPreference = "Continue"
    docker rm -f $srcContainer 2>&1 | Out-Null
    docker rm -f $dstContainer 2>&1 | Out-Null
    if (Test-Path $work) { Remove-Item $work -Recurse -Force -ErrorAction SilentlyContinue }
}
