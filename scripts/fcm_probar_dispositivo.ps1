# Login seguro + un solo POST /dispositivos-push/probar al usuario autenticado.
# No imprime tokens JWT ni SA. Uso: tras instalar la APK e iniciar sesión en el teléfono.
param(
    [string]$BaseUrl = "https://mycar-backend-1dxi.onrender.com/"
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

function Read-Secret([string]$title, [string]$label) {
    $f = New-Object System.Windows.Forms.Form
    $f.Text = $title; $f.Width = 420; $f.Height = 160; $f.StartPosition = "CenterScreen"
    $l = New-Object System.Windows.Forms.Label; $l.Text = $label; $l.Left = 12; $l.Top = 16; $l.Width = 380
    $t = New-Object System.Windows.Forms.TextBox; $t.Left = 12; $t.Top = 44; $t.Width = 380; $t.UseSystemPasswordChar = $true
    $ok = New-Object System.Windows.Forms.Button; $ok.Text = "OK"; $ok.Left = 220; $ok.Top = 80; $ok.DialogResult = [System.Windows.Forms.DialogResult]::OK
    $c = New-Object System.Windows.Forms.Button; $c.Text = "Cancelar"; $c.Left = 300; $c.Top = 80; $c.DialogResult = [System.Windows.Forms.DialogResult]::Cancel
    $f.Controls.AddRange(@($l, $t, $ok, $c)); $f.AcceptButton = $ok; $f.CancelButton = $c
    if ($f.ShowDialog() -ne "OK") { throw "Cancelado" }
    return $t.Text
}

$base = $BaseUrl.TrimEnd("/") + "/"
$correo = Read-Secret "MyCar FCM" "Correo de la cuenta de prueba:"
$pass = Read-Secret "MyCar FCM" "Contraseña:"
$idInst = [guid]::NewGuid().ToString()

Write-Host "Login contra $base ..."
$loginBody = @{ correo = $correo; contrasena = $pass; idInstalacion = $idInst } | ConvertTo-Json
$login = Invoke-RestMethod -Uri ($base + "api/v1/auth/login") -Method POST -ContentType "application/json" -Body $loginBody
if (-not $login.accessToken) { throw "Login sin accessToken" }
$auth = @{ Authorization = "Bearer $($login.accessToken)" }

Write-Host "Esperando token FCM registrado por la app (hasta 90s)..."
$deadline = (Get-Date).AddSeconds(90)
$registrado = $false
do {
    Start-Sleep -Seconds 5
    # El token lo registra la app con su idInstalacion; aquí solo disparamos probar si ya hay token del usuario.
    try {
        $resp = Invoke-WebRequest -Uri ($base + "api/v1/dispositivos-push/probar") -Method POST -Headers $auth -UseBasicParsing -TimeoutSec 30
        $json = $resp.Content | ConvertFrom-Json
        Write-Host ("probar HTTP={0} ok={1} tokens={2} enviados={3} invalidos={4} errores={5}" -f `
            $resp.StatusCode, $json.ok, $json.tokens, $json.enviados, $json.invalidos, $json.errores)
        if ($json.tokens -gt 0) { $registrado = $true; break }
        Write-Host "Aún 0 tokens: abre la app, inicia sesión y acepta notificaciones."
    } catch {
        $code = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
        Write-Host "probar pendiente HTTP=$code — $($_.Exception.Message)"
    }
} while ((Get-Date) -lt $deadline)

if (-not $registrado) {
    Write-Host "Sin token activo. Instala/abre la APK, inicia sesión con esta cuenta y vuelve a ejecutar el script."
    exit 2
}
Write-Host "Envío controlado solicitado (solo tokens de esta sesión/usuario)."
