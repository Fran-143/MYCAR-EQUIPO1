# Registra (o muestra) una tarea de Windows Task Scheduler para sync semanal del vault local.
# No requiere admin si se registra para el usuario actual.
# StartWhenAvailable = recupera ejecuciones perdidas si el PC estaba apagado.
#
# Uso:
#   powershell -ExecutionPolicy Bypass -File scripts/ops/register_local_vault_task.ps1
#   ... -WhatIfShow   # solo imprime el comando schtasks
param(
    [string]$TaskName = "MyCar-LocalBackupVault-Sync",
    [string]$RepoRoot = "",
    [string]$MyCarSecureRoot = "C:\Proyectos\MyCarSecure",
    # Domingo 10:00 hora local (tras cron Neon 01:17 Lima / artifact ya disponible)
    [string]$ScheduleTime = "10:00",
    [switch]$WhatIfShow,
    [switch]$Unregister
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}
$sync = Join-Path $RepoRoot "scripts\ops\sync_local_backup_vault.ps1"
if (!(Test-Path -LiteralPath $sync)) { throw "Falta $sync" }

$logDir = Join-Path $MyCarSecureRoot "vault\registry"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$logFile = Join-Path $logDir "task_scheduler.log"

# Wrapper: sync GH + si falla, no toca Backups\; log append
$wrapper = Join-Path $logDir "run_sync_task.ps1"
$wrapperContent = @"
`$ErrorActionPreference = 'Stop'
`$ts = Get-Date -Format o
Add-Content -LiteralPath '$logFile' -Value (`"`$ts START`")
try {
  # Token efímero desde Git Credential Manager (no se escribe en disco ni en el repo).
  `$credIn = \"protocol=https``nhost=github.com``n``n\"
  `$credOut = `$credIn | & git credential-manager get 2>`$null
  `$tok = (`$credOut | Where-Object { `$_ -like 'password=*' }) -replace '^password=',''
  if ([string]::IsNullOrWhiteSpace(`$tok)) {
    throw 'Sin credencial GitHub en Credential Manager. Ejecuta: gh auth login  (o autentica git push una vez).'
  }
  `$env:GH_TOKEN = `$tok
  powershell -NoProfile -ExecutionPolicy Bypass -File '$sync' -MyCarSecureRoot '$MyCarSecureRoot'
  `$code = `$LASTEXITCODE
  Remove-Item Env:GH_TOKEN -ErrorAction SilentlyContinue
  if (`$code -ne 0) {
    Add-Content -LiteralPath '$logFile' -Value ((Get-Date -Format o) + ' FAIL exit=' + `$code)
    exit `$code
  }
  Add-Content -LiteralPath '$logFile' -Value ((Get-Date -Format o) + ' OK exit=' + `$code)
} catch {
  Remove-Item Env:GH_TOKEN -ErrorAction SilentlyContinue
  Add-Content -LiteralPath '$logFile' -Value ((Get-Date -Format o) + ' FAIL ' + `$_.Exception.Message)
  exit 1
}
"@
Set-Content -LiteralPath $wrapper -Value $wrapperContent -Encoding UTF8

if ($Unregister) {
    schtasks /Delete /TN $TaskName /F 2>$null
    Write-Host "Tarea eliminada (si existía): $TaskName"
    exit 0
}

# Domingo semanal; /Z no aplica; usamos /F replace; StartWhenAvailable vía XML
$xmlPath = Join-Path $logDir "mycar_vault_task.xml"
$userId = "$env:USERDOMAIN\$env:USERNAME"
$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>MyCar: sync artifact Neon cifrado a vault local 4+1 (costo `$0, sin R2)</Description>
  </RegistrationInfo>
  <Triggers>
    <CalendarTrigger>
      <StartBoundary>2026-01-04T${ScheduleTime}:00</StartBoundary>
      <Enabled>true</Enabled>
      <ScheduleByWeek>
        <WeeksInterval>1</WeeksInterval>
        <DaysOfWeek><Sunday /></DaysOfWeek>
      </ScheduleByWeek>
    </CalendarTrigger>
  </Triggers>
  <Principals>
    <Principal id="Author">
      <UserId>$userId</UserId>
      <LogonType>InteractiveToken</LogonType>
      <RunLevel>LeastPrivilege</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>true</RunOnlyIfNetworkAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <ExecutionTimeLimit>PT2H</ExecutionTimeLimit>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>powershell.exe</Command>
      <Arguments>-NoProfile -ExecutionPolicy Bypass -File "$wrapper"</Arguments>
      <WorkingDirectory>$RepoRoot</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"@
# Save as UTF-16 LE (Unicode) for schtasks /XML
$utf16 = New-Object System.Text.UnicodeEncoding $false, $true
[System.IO.File]::WriteAllText($xmlPath, $xml, $utf16)

$cmd = "schtasks /Create /TN `"$TaskName`" /XML `"$xmlPath`" /F"
if ($WhatIfShow) {
    Write-Host $cmd
    Write-Host "Wrapper=$wrapper Log=$logFile"
    exit 0
}

cmd /c $cmd
if ($LASTEXITCODE -ne 0) { throw "schtasks falló ($LASTEXITCODE). Prueba ejecutar como usuario interactivo." }
Write-Host "OK tarea=$TaskName domingo $ScheduleTime StartWhenAvailable=true"
Write-Host "Comprobar: schtasks /Query /TN `"$TaskName`" /V /FO LIST"
Write-Host "Log: $logFile"
Write-Host "Tras un domingo: revisar $MyCarSecureRoot\vault\weekly y registry\sync_log.csv"
