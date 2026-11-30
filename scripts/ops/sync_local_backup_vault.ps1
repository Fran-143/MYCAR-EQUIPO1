# Descarga/importa backups Neon cifrados (.sql.age) al vault LOCAL 4+1 bajo MyCarSecure.
# Política costo $0: sin R2. No usa Neon ni la clave privada age.
#
# Rutas por defecto (fuera del repo Git; NO usar Descargas):
#   Raíz segura:     C:\Proyectos\MyCarSecure
#   Backups (copia de trabajo / solo lectura del sync): C:\Proyectos\MyCarSecure\Backups
#   Vault 4+1:       C:\Proyectos\MyCarSecure\vault
#   Clave age:       %USERPROFILE%\MyCarSecure\mycar-neon-backup-age.key  (independiente; NUNCA en vault/repo)
#
# Uso:
#   -ListOnly
#   -SeedFromLocal          # importa ZIP/age desde Backups\ (sin borrar esos archivos)
#   -DryRun                 # retención sin eliminaciones
#   -VaultRoot / -BackupsDir
param(
    [string]$Repo = "Fran-143/MYCAR-EQUIPO1",
    [string]$MyCarSecureRoot = "C:\Proyectos\MyCarSecure",
    [string]$VaultRoot = "",
    [string]$BackupsDir = "",
    [string]$Workflow = "mycar-backup-neon.yml",
    [int]$KeepWeekly = 4,
    [int]$MaxRunsToScan = 20,
    [switch]$DryRun,
    [switch]$ListOnly,
    [switch]$SeedFromLocal,
    [string]$LocalZipOrDir = ""
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($VaultRoot)) {
    $VaultRoot = Join-Path $MyCarSecureRoot "vault"
}
if ([string]::IsNullOrWhiteSpace($BackupsDir)) {
    $BackupsDir = Join-Path $MyCarSecureRoot "Backups"
}

$script:SyncOk = $false
$root = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$retentionPy = Join-Path $root "scripts\ops\backup_vault_retention.py"
if (!(Test-Path -LiteralPath $retentionPy)) { throw "Falta $retentionPy" }

function Get-PythonCmd {
    try {
        $null = & py -3 -c "import sys; print(1)" 2>$null
        if ($LASTEXITCODE -eq 0) { return @{ Exe = "py"; Prefix = @("-3") } }
    } catch {}
    foreach ($c in @("python", "python3")) {
        try {
            $null = & $c -c "import sys; print(1)" 2>$null
            if ($LASTEXITCODE -eq 0) { return @{ Exe = $c; Prefix = @() } }
        } catch {}
    }
    throw "Python 3 no encontrado"
}

function Write-Registry([string]$line) {
    $regDir = Join-Path $VaultRoot "registry"
    New-Item -ItemType Directory -Path $regDir -Force | Out-Null
    Add-Content -LiteralPath (Join-Path $regDir "sync_log.csv") -Value $line -Encoding utf8
}

function Get-Sha256([string]$path) {
    return (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Test-AgeAlreadyInVault([string]$ageName, [string]$sha) {
    $dest = Join-Path $VaultRoot "weekly\$ageName"
    if (!(Test-Path -LiteralPath $dest)) { return $false }
    $existing = Get-Sha256 $dest
    if ($existing -ne $sha.ToLowerInvariant()) {
        throw "CONFLICTO: $ageName ya existe en vault con SHA distinto (no se sobrescribe)."
    }
    return $true
}

function Invoke-Retention([string]$sourceDir) {
    $py = Get-PythonCmd
    $jsonOut = Join-Path ([System.IO.Path]::GetTempPath()) ("mycar-ret-" + [guid]::NewGuid().ToString("N") + ".json")
    $argList = @()
    $argList += $py.Prefix
    $argList += @(
        $retentionPy,
        "--backend", "local",
        "--local-root", $VaultRoot,
        "--source-dir", $sourceDir,
        "--keep-weekly", "$KeepWeekly",
        "--json-out", $jsonOut
    )
    if ($DryRun) { $argList += "--dry-run" }
    & $py.Exe @argList
    if ($LASTEXITCODE -ne 0) {
        throw "backup_vault_retention.py falló (exit $LASTEXITCODE) — sync NO exitoso"
    }
    $result = Get-Content -LiteralPath $jsonOut -Raw -ErrorAction SilentlyContinue
    if ($result) { Write-Host $result }
    Remove-Item -LiteralPath $jsonOut -Force -ErrorAction SilentlyContinue
    return $true
}

function Find-AgeAndEvidence([string]$dir) {
    $ages = @(Get-ChildItem -Path $dir -Recurse -Filter "*.sql.age" -File -ErrorAction SilentlyContinue)
    if ($ages.Count -ne 1) {
        return $null
    }
    $age = $ages[0]
    $stamp = if ($age.Name -match "(\d{8}_\d{6})") { $Matches[1] } else { $null }
    $ev = $null
    if ($stamp) {
        $cand = Join-Path $age.Directory.FullName "backup_evidence_$stamp.txt"
        if (Test-Path -LiteralPath $cand) { $ev = Get-Item -LiteralPath $cand }
    }
    if (-not $ev) {
        $evs = @(Get-ChildItem -Path $dir -Recurse -Filter "backup_evidence_*.txt" -File -ErrorAction SilentlyContinue)
        if ($evs.Count -eq 1) { $ev = $evs[0] }
    }
    return @{ Age = $age; Evidence = $ev; Stamp = $stamp; SourceDir = $age.Directory.FullName }
}

function Assert-EvidenceMatchesAge($bundle) {
    $age = $bundle.Age
    $sha = Get-Sha256 $age.FullName
    $bytes = $age.Length
    if ($bytes -lt 32) { throw "age demasiado pequeño: $bytes" }
    if ($bundle.Evidence) {
        $txt = Get-Content -LiteralPath $bundle.Evidence.FullName -Raw
        if ($txt -match "(?im)^age_bytes=(\d+)") {
            $exp = [int64]$Matches[1]
            if ($exp -ne $bytes) {
                throw "INTEGRITY: age_bytes evidencia=$exp pero archivo=$bytes"
            }
        }
        if ($txt -match "(?im)^age_sha256=([A-Fa-f0-9]{64})") {
            $expSha = $Matches[1].ToLowerInvariant()
            if ($expSha -ne $sha) {
                throw "INTEGRITY: age_sha256 evidencia=$expSha descargado=$sha"
            }
        }
        Write-Host "Evidence OK (age_bytes/sha coherentes con archivo)."
    } else {
        Write-Host "WARN: sin backup_evidence_*.txt; se usará solo SHA del .age"
    }
    return $sha
}

function Import-AgeBundle($bundle, [string]$sourceLabel) {
    $sha = Assert-EvidenceMatchesAge $bundle
    $age = $bundle.Age
    if (Test-AgeAlreadyInVault $age.Name $sha) {
        Write-Host "IDEMPOTENT: $($age.Name) ya está en vault con mismo SHA — skip retención (sin duplicar)."
        Write-Registry ("{0:u},source={1},file={2},bytes={3},sha256={4},status=idempotent_skip,dry_run={5}" -f (Get-Date).ToUniversalTime(), $sourceLabel, $age.Name, $age.Length, $sha, [bool]$DryRun)
        $script:SyncOk = $true
        return
    }
    # Staging copy so vault nunca apunta a Backups\ originales
    $stage = Join-Path ([System.IO.Path]::GetTempPath()) ("mycar-stage-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $stage | Out-Null
    try {
        Copy-Item -LiteralPath $age.FullName -Destination (Join-Path $stage $age.Name)
        if ($bundle.Evidence) {
            Copy-Item -LiteralPath $bundle.Evidence.FullName -Destination (Join-Path $stage $bundle.Evidence.Name)
        }
        $null = Invoke-Retention $stage
        Write-Registry ("{0:u},source={1},file={2},bytes={3},sha256={4},status=ok,dry_run={5}" -f (Get-Date).ToUniversalTime(), $sourceLabel, $age.Name, $age.Length, $sha, [bool]$DryRun)
        $script:SyncOk = $true
        Write-Host "IMPORT_OK file=$($age.Name) sha256=$sha"
    }
    finally {
        Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue
    }
}

function Import-FromZip([string]$zipPath, [string]$sourceLabel) {
    if (!(Test-Path -LiteralPath $zipPath)) { throw "No existe ZIP: $zipPath" }
    $zipSha = Get-Sha256 $zipPath
    Write-Host "ZIP=$zipPath sha256=$zipSha bytes=$((Get-Item $zipPath).Length)"

    # Si hay RESTORE_DRILL_* junto al zip, comparar zip_sha256
    $dir = Split-Path -Parent $zipPath
    $drills = @(Get-ChildItem -Path $dir -Filter "RESTORE_DRILL_*.txt" -File -ErrorAction SilentlyContinue)
    foreach ($d in $drills) {
        $t = Get-Content -LiteralPath $d.FullName -Raw
        if ($t -match "(?im)^zip_sha256=([A-Fa-f0-9]{64})") {
            $exp = $Matches[1].ToUpperInvariant()
            if ($exp -ne $zipSha.ToUpperInvariant()) {
                throw "INTEGRITY FAIL: zip_sha256 drill=$exp actual=$zipSha ($($d.Name))"
            }
            Write-Host "ZIP SHA coincide con $($d.Name)"
        }
    }

    $extract = Join-Path ([System.IO.Path]::GetTempPath()) ("mycar-zip-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $extract | Out-Null
    try {
        Expand-Archive -LiteralPath $zipPath -DestinationPath $extract -Force
        $bundle = Find-AgeAndEvidence $extract
        if (-not $bundle) { throw "ZIP sin exactamente 1 *.sql.age válido" }
        Import-AgeBundle $bundle "$sourceLabel;zip_sha=$zipSha"
    }
    finally {
        Remove-Item -LiteralPath $extract -Recurse -Force -ErrorAction SilentlyContinue
    }
}

Write-Host "=== MyCar local vault sync (costo `$0) ==="
Write-Host "MyCarSecureRoot=$MyCarSecureRoot"
Write-Host "BackupsDir(read-only)=$BackupsDir"
Write-Host "VaultRoot=$VaultRoot DryRun=$DryRun SeedFromLocal=$SeedFromLocal"

New-Item -ItemType Directory -Path $VaultRoot -Force | Out-Null

# --- Seed desde backups locales existentes (no modifica originales) ---
if ($SeedFromLocal) {
    $target = $LocalZipOrDir
    if ([string]::IsNullOrWhiteSpace($target)) {
        $zips = @(Get-ChildItem -Path $BackupsDir -Filter "mycar-neon-backup-age-*.zip" -File -ErrorAction SilentlyContinue | Sort-Object LastWriteTime -Descending)
        if ($zips.Count -eq 0) {
            $ages = @(Get-ChildItem -Path $BackupsDir -Filter "*.sql.age" -File -ErrorAction SilentlyContinue)
            if ($ages.Count -eq 1) { $target = $ages[0].Directory.FullName }
            else { throw "SeedFromLocal: no hay ZIP/age en $BackupsDir" }
        } else {
            $target = $zips[0].FullName
        }
    }
    Write-Host "SEED desde (solo lectura): $target"
    if ((Test-Path -LiteralPath $target) -and ((Get-Item $target).PSIsContainer)) {
        $bundle = Find-AgeAndEvidence $target
        if (-not $bundle) { throw "Directorio seed sin .sql.age válido" }
        Import-AgeBundle $bundle "local_dir:$target"
    } else {
        Import-FromZip $target "local_zip:$target"
    }
    if (-not $script:SyncOk) { throw "Seed incompleto — no se registra éxito" }
    Write-Host "OK seed. Originales en Backups\ intactos."
    Write-Host "Clave age: NO usada (mantener fuera de Backups/vault)."
    exit 0
}

# --- GitHub Actions: buscar corrida main con artifact .sql.age válido ---
$ghCmd = $null
$gh = Get-Command gh -ErrorAction SilentlyContinue
if ($gh) { $ghCmd = $gh.Source }
else {
    $cand = Join-Path ${env:ProgramFiles} "GitHub CLI\gh.exe"
    if (Test-Path $cand) { $ghCmd = $cand }
}
if (-not $ghCmd) { throw "gh CLI no encontrado" }

$runsJson = & $ghCmd -R $Repo run list --workflow=$Workflow --status success --limit $MaxRunsToScan --json databaseId,event,displayTitle,createdAt,url,headBranch,headSha
if ($LASTEXITCODE -ne 0) { throw "gh run list falló" }
$runs = $runsJson | ConvertFrom-Json
$candidates = @($runs | Where-Object {
    $_.event -in @("schedule", "workflow_dispatch") -and $_.headBranch -eq "main"
})
if ($candidates.Count -eq 0) {
    throw "No hay corridas success schedule/dispatch en branch main"
}

Write-Host "Corridas main candidatas (se probará hasta hallar .sql.age):"
$candidates | Select-Object -First 8 | ForEach-Object {
    Write-Host ("  id={0} event={1} at={2}" -f $_.databaseId, $_.event, $_.createdAt)
}

if ($ListOnly) {
    Write-Host "ListOnly: fin."
    exit 0
}

$imported = $false
foreach ($run in $candidates) {
    $runId = $run.databaseId
    $work = Join-Path ([System.IO.Path]::GetTempPath()) ("mycar-dl-" + [guid]::NewGuid().ToString("N"))
    New-Item -ItemType Directory -Path $work | Out-Null
    try {
        Write-Host "Probando run $runId ($($run.event)) ..."
        & $ghCmd -R $Repo run download $runId -D $work 2>$null
        if ($LASTEXITCODE -ne 0) {
            Write-Host "  skip: sin artifacts descargables"
            continue
        }
        $bundle = Find-AgeAndEvidence $work
        if (-not $bundle) {
            Write-Host "  skip: no hay exactamente 1 *.sql.age (validate-only u otro)"
            continue
        }
        Import-AgeBundle $bundle "gh_run:$runId;$($run.event)"
        $imported = $true
        break
    }
    catch {
        Write-Host "  fail run $runId : $($_.Exception.Message)"
        # No registrar éxito; probar siguiente
        $script:SyncOk = $false
        continue
    }
    finally {
        Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue
    }
}

if (-not $imported -or -not $script:SyncOk) {
    Write-Registry ("{0:u},status=failed_no_valid_artifact,dry_run={1}" -f (Get-Date).ToUniversalTime(), [bool]$DryRun)
    throw "No se encontró corrida main con backup .sql.age válido — sync NO exitoso"
}

Write-Host "OK: vault local=$VaultRoot"
Write-Host "Backups originales intactos en $BackupsDir"
Write-Host "R2 desactivado. Clave age fuera de este flujo."
exit 0
