# Prepara / valida restauración local age (SIN respaldo completo).
# - Comprueba vault, identity age Supabase (no Neon), recipient
# - Roundtrip lab en TEMP (no toca objects/ del vault)
# - Imprime el comando de restore_object cuando exista un snapshot
param(
    [string]$VaultRoot = "C:\Proyectos\MyCarSecure\SupabaseStorage",
    [string]$AgeIdentity = "",
    [string]$AgeRecipientFile = ""
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($AgeIdentity)) {
    $AgeIdentity = Join-Path $env:USERPROFILE "MyCarSecure\mycar-supabase-storage-age.key"
}
if ([string]::IsNullOrWhiteSpace($AgeRecipientFile)) {
    $AgeRecipientFile = Join-Path $env:USERPROFILE "MyCarSecure\mycar-supabase-storage-age.recipient.txt"
}

$checks = [ordered]@{
    vault_exists = Test-Path -LiteralPath $VaultRoot
    objects_dir = Test-Path -LiteralPath (Join-Path $VaultRoot "objects")
    snapshots_weekly = Test-Path -LiteralPath (Join-Path $VaultRoot "snapshots\weekly")
    age_identity = Test-Path -LiteralPath $AgeIdentity
    age_recipient_file = Test-Path -LiteralPath $AgeRecipientFile
    age_cli = [bool](Get-Command age -ErrorAction SilentlyContinue)
}

if (-not $checks.vault_exists) { throw "Vault missing: $VaultRoot" }
if (-not $checks.age_identity) { throw "Missing age identity (Supabase): $AgeIdentity" }
if (-not $checks.age_recipient_file) { throw "Missing recipient file: $AgeRecipientFile" }
if (-not $checks.age_cli) { throw "age CLI not in PATH" }

$recip = (Get-Content -Raw -LiteralPath $AgeRecipientFile).Trim()
if ($recip -notmatch '^age1') { throw "Recipient file does not look like age1…" }

$lab = Join-Path $env:TEMP ("mycar-sb-restore-lab-" + [guid]::NewGuid().ToString("n"))
New-Item -ItemType Directory -Path $lab | Out-Null
try {
    $plain = Join-Path $lab "probe.txt"
    $enc = Join-Path $lab "probe.txt.age"
    $out = Join-Path $lab "probe.out.txt"
    Set-Content -LiteralPath $plain -Value "mycar-supabase-restore-lab" -NoNewline
    & age -r $recip -o $enc $plain
    if ($LASTEXITCODE -ne 0) { throw "age encrypt failed" }
    & age -d -i $AgeIdentity -o $out $enc
    if ($LASTEXITCODE -ne 0) { throw "age decrypt failed" }
    $ok = ((Get-Content -Raw -LiteralPath $plain) -eq (Get-Content -Raw -LiteralPath $out))
    $checks["age_roundtrip_lab"] = $ok
    if (-not $ok) { throw "age roundtrip mismatch" }
} finally {
    Remove-Item -LiteralPath $lab -Recurse -Force -ErrorAction SilentlyContinue
}

$weekly = Join-Path $VaultRoot "snapshots\weekly"
$snaps = @()
if (Test-Path -LiteralPath $weekly) {
    $snaps = @(Get-ChildItem -LiteralPath $weekly -Filter "snap_*.json.age" -ErrorAction SilentlyContinue)
}
$checks["weekly_snapshots"] = $snaps.Count

Write-Host ($checks | ConvertTo-Json -Compress)
Write-Host "VaultRoot=$VaultRoot"
Write-Host "AgeIdentity=present (path not printed)"
Write-Host "AgeRecipient=age1… len=$($recip.Length)"

if ($snaps.Count -eq 0) {
    Write-Host "RESTORE_DRILL: pending first real backup snapshot"
    Write-Host "After backup, example (replace KEY_FP / bucket):"
    Write-Host "  py -3 scripts/ops/supabase_storage_backup.py --vault-root `"$VaultRoot`" --allow-real --auth-mode auth_user --age-recipient <age1> --age-identity <key>  # engine restore via Python API / future wrapper"
} else {
    Write-Host "RESTORE_DRILL: $($snaps.Count) weekly snapshot(s) available"
}

Write-Host "PREP_OK"
exit 0
