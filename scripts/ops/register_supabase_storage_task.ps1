# Registra la tarea MyCar-SupabaseBackup-Sync (DESACTIVADA por defecto).
# Domingo 12:00 hora local (Perú); StartWhenAvailable=true; IgnoreNew (sin solapes).
# Independiente de MyCar-LocalBackupVault-Sync (Neon, 10:00).
#
#   powershell -File scripts/ops/register_supabase_storage_task.ps1
#   ... -Enable   # SOLO tras autorización explícita del operador
#   ... -WhatIfShow
#   ... -Unregister
param(
    [string]$TaskName = "MyCar-SupabaseBackup-Sync",
    [string]$RepoRoot = "",
    [string]$VaultRoot = "C:\Proyectos\MyCarSecure\SupabaseStorage",
    [string]$ScheduleTime = "12:00",
    [switch]$Enable,
    [switch]$WhatIfShow,
    [switch]$Unregister
)

$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($RepoRoot)) {
    $RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
}
$sync = Join-Path $RepoRoot "scripts\ops\sync_supabase_storage_backup.ps1"
if (!(Test-Path -LiteralPath $sync)) { throw "Falta $sync" }

$logDir = Join-Path $VaultRoot "registry"
New-Item -ItemType Directory -Path $logDir -Force | Out-Null
$logFile = Join-Path $logDir "task_scheduler.log"

$enabledXml = if ($Enable) { "true" } else { "false" }

$ageRecipFile = Join-Path $env:USERPROFILE "MyCarSecure\mycar-supabase-storage-age.recipient.txt"
$ageIdent = Join-Path $env:USERPROFILE "MyCarSecure\mycar-supabase-storage-age.key"
$wrapper = Join-Path $logDir "run_supabase_backup_task.ps1"
$wrapperContent = @"
`$ErrorActionPreference = 'Stop'
`$ts = Get-Date -Format o
Add-Content -LiteralPath '$logFile' -Value ("`$ts TASK_START")
try {
  `$recipFile = '$ageRecipFile'
  `$ident = '$ageIdent'
  if (!(Test-Path -LiteralPath `$recipFile)) { throw "Falta recipient age: `$recipFile" }
  if (!(Test-Path -LiteralPath `$ident)) { throw "Falta identity age: `$ident" }
  `$recip = (Get-Content -Raw -LiteralPath `$recipFile).Trim()
  powershell -NoProfile -ExecutionPolicy Bypass -File '$sync' -VaultRoot '$VaultRoot' -AllowReal -ApplyAcl -AgeRecipient `$recip -AgeIdentity `$ident
  `$code = `$LASTEXITCODE
  if (`$code -ne 0) {
    Add-Content -LiteralPath '$logFile' -Value ((Get-Date -Format o) + ' TASK_FAIL exit=' + `$code)
    exit `$code
  }
  Add-Content -LiteralPath '$logFile' -Value ((Get-Date -Format o) + ' TASK_OK exit=' + `$code)
} catch {
  Add-Content -LiteralPath '$logFile' -Value ((Get-Date -Format o) + ' TASK_FAIL ' + `$_.Exception.Message)
  exit 1
}
"@
Set-Content -LiteralPath $wrapper -Value $wrapperContent -Encoding UTF8

if ($Unregister) {
    schtasks /Delete /TN $TaskName /F 2>$null
    Write-Host "Tarea eliminada (si existía): $TaskName"
    exit 0
}

$userId = "$env:USERDOMAIN\$env:USERNAME"
$xmlPath = Join-Path $logDir "mycar_supabase_backup_task.xml"
$xml = @"
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo>
    <Description>MyCar: backup local cifrado Supabase Storage (costo `$0, sin R2). Independiente de Neon.</Description>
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
    <Enabled>$enabledXml</Enabled>
    <ExecutionTimeLimit>PT3H</ExecutionTimeLimit>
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
$utf16 = New-Object System.Text.UnicodeEncoding $false, $true
[System.IO.File]::WriteAllText($xmlPath, $xml, $utf16)

$cmd = "schtasks /Create /TN `"$TaskName`" /XML `"$xmlPath`" /F"
if ($WhatIfShow) {
    Write-Host $cmd
    Write-Host "Enabled=$enabledXml Wrapper=$wrapper Log=$logFile"
    Write-Host "NOT activating AllowReal downloads until operator authorizes."
    exit 0
}

cmd /c $cmd
if ($LASTEXITCODE -ne 0) { throw "schtasks falló ($LASTEXITCODE)" }
Write-Host "OK tarea=$TaskName domingo $ScheduleTime StartWhenAvailable=true Enabled=$enabledXml"
if (-not $Enable) {
    Write-Host "Tarea REGISTRADA PERO DESACTIVADA. Activar solo con -Enable tras autorización."
}
Write-Host "Comprobar: schtasks /Query /TN `"$TaskName`" /V /FO LIST"
Write-Host "Log: $logFile"
