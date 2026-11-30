# Descarga el último artifact cifrado de mycar-backup-neon y aplica retención 4+1
# en un vault LOCAL (filesystem). Costo $0: sin R2, sin cloud de pago.
#
# Requisitos: gh autenticado; Python 3. NO necesita Neon ni clave privada age.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File scripts/ops/sync_local_backup_vault.ps1
#   ... -DryRun
#   ... -VaultRoot "D:\MyCarSecure\vault"
#   ... -ListOnly
param(
    [string]$Repo = "Fran-143/MYCAR-EQUIPO1",
    [string]$VaultRoot = $(Join-Path $env:USERPROFILE "MyCarSecure\vault"),
    [string]$Workflow = "mycar-backup-neon.yml",
    [int]$KeepWeekly = 4,
    [switch]$DryRun,
    [switch]$ListOnly
)

$ErrorActionPreference = "Stop"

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
    throw "Python 3 no encontrado (py -3 / python / python3)"
}

$ghCmd = $null
$gh = Get-Command gh -ErrorAction SilentlyContinue
if ($gh) { $ghCmd = $gh.Source }
else {
    $cand = Join-Path ${env:ProgramFiles} "GitHub CLI\gh.exe"
    if (Test-Path $cand) { $ghCmd = $cand }
}
if (-not $ghCmd) { throw "gh CLI no encontrado. Instala GitHub CLI y autentica (gh auth login)." }

Write-Host "=== MyCar local vault sync (costo `$0) ==="
Write-Host "Repo=$Repo Workflow=$Workflow VaultRoot=$VaultRoot DryRun=$DryRun"

$runsJson = & $ghCmd -R $Repo run list --workflow=$Workflow --status success --limit 15 --json databaseId,event,displayTitle,createdAt,url,headBranch
if ($LASTEXITCODE -ne 0) { throw "gh run list falló" }
$runs = $runsJson | ConvertFrom-Json
$candidates = @($runs | Where-Object { $_.event -in @("schedule", "workflow_dispatch") -and $_.headBranch -eq "main" })
if ($candidates.Count -eq 0) {
    $candidates = @($runs | Where-Object { $_.event -in @("schedule", "workflow_dispatch") })
}
if ($candidates.Count -eq 0) { throw "No hay corridas success schedule/dispatch de $Workflow" }

Write-Host "Corridas candidatas:"
$candidates | Select-Object -First 5 | ForEach-Object {
    Write-Host ("  id={0} event={1} at={2} {3}" -f $_.databaseId, $_.event, $_.createdAt, $_.url)
}

if ($ListOnly) {
    Write-Host "ListOnly: fin (sin descarga)."
    exit 0
}

$runId = $candidates[0].databaseId
$work = Join-Path ([System.IO.Path]::GetTempPath()) ("mycar-vault-sync-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $work | Out-Null
$dl = Join-Path $work "download"
New-Item -ItemType Directory -Path $dl | Out-Null

try {
    Write-Host "Descargando artifacts del run $runId ..."
    & $ghCmd -R $Repo run download $runId -D $dl
    if ($LASTEXITCODE -ne 0) { throw "gh run download falló (exit $LASTEXITCODE)" }

    $ages = @(Get-ChildItem -Path $dl -Recurse -Filter "*.sql.age" -File)
    if ($ages.Count -ne 1) {
        throw "Se esperaba 1 archivo .sql.age en artifacts; hay $($ages.Count). Revisa el run $runId."
    }
    $age = $ages[0]
    $srcDir = $age.Directory.FullName

    $sha = (Get-FileHash -LiteralPath $age.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    $bytes = $age.Length
    Write-Host "Downloaded age=$($age.Name) bytes=$bytes sha256=$sha"

    $regDir = Join-Path $VaultRoot "registry"
    New-Item -ItemType Directory -Path $regDir -Force | Out-Null
    $regLine = "{0:u},run={1},file={2},bytes={3},sha256={4},dry_run={5}" -f (Get-Date).ToUniversalTime(), $runId, $age.Name, $bytes, $sha, [bool]$DryRun
    Add-Content -LiteralPath (Join-Path $regDir "sync_log.csv") -Value $regLine -Encoding utf8

    $py = Get-PythonCmd
    $jsonOut = Join-Path $work "retention_result.json"
    $argList = @()
    $argList += $py.Prefix
    $argList += @(
        $retentionPy,
        "--backend", "local",
        "--local-root", $VaultRoot,
        "--source-dir", $srcDir,
        "--keep-weekly", "$KeepWeekly",
        "--json-out", $jsonOut
    )
    if ($DryRun) { $argList += "--dry-run" }

    Write-Host "Aplicando retención 4+1 en vault local (verify SHA antes de borrar)..."
    & $py.Exe @argList
    if ($LASTEXITCODE -ne 0) { throw "backup_vault_retention.py falló (exit $LASTEXITCODE)" }

    if (Test-Path $jsonOut) {
        Write-Host "--- retention result ---"
        Get-Content -LiteralPath $jsonOut -Raw
    }

    Write-Host "OK: vault local actualizado en $VaultRoot"
    Write-Host "Clave privada age: NO se usa en este script (permanece offline)."
    Write-Host "R2: no usado (política costo `$0)."
}
finally {
    if (Test-Path $work) { Remove-Item -LiteralPath $work -Recurse -Force -ErrorAction SilentlyContinue }
}
