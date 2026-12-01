# Monitor de progreso del respaldo (no inicia otro run; respeta mutex).
param(
    [string]$VaultRoot = "C:\Proyectos\MyCarSecure\SupabaseStorage",
    [int]$IntervalSec = 5,
    [int]$MaxWaitSec = 7200
)
$ErrorActionPreference = "Continue"
$deadline = (Get-Date).AddSeconds($MaxWaitSec)
while ((Get-Date) -lt $deadline) {
    $progPath = Join-Path $VaultRoot "state\progress.json"
    $meterPath = Join-Path $VaultRoot "state\egress_meter.json"
    $lockPath = Join-Path $VaultRoot "state\run.lock"
    $ckPath = Join-Path $VaultRoot "state\checkpoint.json"
    $objs = 0
    try {
        $objs = @(Get-ChildItem (Join-Path $VaultRoot "objects") -Recurse -File -EA SilentlyContinue).Count
    } catch {}
    $py = @(Get-Process python*,py* -EA SilentlyContinue | Where-Object { $_.ProcessName -match '^(python|py)$' })
    $lockHeld = $false
    try {
        $fs = [System.IO.File]::Open($lockPath, 'Open', 'Read', 'None')
        $fs.Close()
    } catch {
        if (Test-Path $lockPath) { $lockHeld = $true }
    }
    $line = "$(Get-Date -Format o) objects_disk=$objs py_procs=$($py.Count) lock_held=$lockHeld"
    if (Test-Path $meterPath) {
        try {
            $m = Get-Content $meterPath -Raw | ConvertFrom-Json
            $line += " run_MB=$([math]::Round($m.last_run_bytes/1MB,2)) month_MB=$([math]::Round($m.month_bytes/1MB,2))"
        } catch {}
    }
    if (Test-Path $progPath) {
        try {
            $p = Get-Content $progPath -Raw | ConvertFrom-Json
            $line += " phase=$($p.phase) $($p.processed)/$($p.total) ($($p.pct)%)"
        } catch {}
    }
    if (Test-Path $ckPath) {
        try {
            $c = Get-Content $ckPath -Raw -EA Stop | ConvertFrom-Json
            $line += " done_fps=$($c.done_fps.Count)"
        } catch {
            $line += " checkpoint=locked_or_busy"
        }
    }
    Write-Host $line
    if (-not $lockHeld -and $py.Count -eq 0) {
        Write-Host "MONITOR: no active backup lock/process"
        break
    }
    Start-Sleep -Seconds $IntervalSec
}
