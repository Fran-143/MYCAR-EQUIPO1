from pathlib import Path

root = Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\android\app\src\main\java\com\mycar\app")

# --- Home ---
p = root / "features/inicio/HomeScreen.kt"
t = p.read_text(encoding="utf-8")
t = t.replace("import androidx.compose.ui.graphics.Brush\n", "")
t = t.replace("import androidx.compose.ui.graphics.Color\n", "")
old = "private val AzulInicio=Color(0xFF079FDC)\nprivate val TintaInicio=Color(0xFF163468)\n\n"
if old not in t:
    raise SystemExit("home constants missing")
t = t.replace(old, "", 1)
anchor = """    var desplegado by remember { mutableStateOf(false) }
    val fondoInicio = MaterialTheme.colorScheme.background
"""
repl = """    var desplegado by remember { mutableStateOf(false) }
    val scheme = MaterialTheme.colorScheme
    val fondoInicio = scheme.background
    val tinta = scheme.onSurface
    val acento = scheme.primary
    val muted = scheme.onSurfaceVariant
    val superficie = scheme.surface
"""
if anchor not in t:
    raise SystemExit("home anchor missing")
t = t.replace(anchor, repl, 1)
t = t.replace("TintaInicio", "tinta")
t = t.replace("AzulInicio", "acento")
t = t.replace("Color(0xFF6881A5)", "muted")
old_card = "colors=CardDefaults.outlinedCardColors(containerColor=Color.White)"
new_card = "colors=CardDefaults.outlinedCardColors(containerColor=superficie)"
if old_card not in t:
    raise SystemExit("home outlined card missing")
t = t.replace(old_card, new_card, 1)
old_tar = "colors=CardDefaults.cardColors(containerColor=Color.White)"
new_tar = "colors=CardDefaults.cardColors(containerColor=MaterialTheme.colorScheme.surface)"
if old_tar not in t:
    raise SystemExit("home tarjeta missing")
t = t.replace(old_tar, new_tar, 1)
if "MiniaturaFotoVehiculo" not in t or "ImagenVehiculoPredeterminada" not in t:
    raise SystemExit("photo rendering lost")
if "Color(" in t or "Color." in t or "TintaInicio" in t or "AzulInicio" in t:
    raise SystemExit("home leftover color hardcode")
p.write_text(t, encoding="utf-8", newline="\n")
print("home ok")

# --- Historial ---
p = root / "features/historial/ui/HistorialMantenimientoScreen.kt"
t = p.read_text(encoding="utf-8")
old = """private val FondoHistorial = Color(0xFFF0F5FA)
private val AzulHistorial = Color(0xFF12285F)
private val CelesteHistorial = Color(0xFF007E98)
"""
if old not in t:
    raise SystemExit("historial constants missing")
t = t.replace(old, "", 1)
repls = [
    ("background(FondoHistorial)", "background(MaterialTheme.colorScheme.background)"),
    ("Surface(color = Color.White", "Surface(color = MaterialTheme.colorScheme.surface"),
    ("containerColor = Color.White", "containerColor = MaterialTheme.colorScheme.surface"),
    ("contentColor = Color.White", "contentColor = MaterialTheme.colorScheme.onPrimary"),
    ("containerColor = AzulHistorial", "containerColor = MaterialTheme.colorScheme.primary"),
    ("containerColor = CelesteHistorial", "containerColor = MaterialTheme.colorScheme.secondary"),
    ("AzulHistorial.copy(alpha = 0.25f)", "MaterialTheme.colorScheme.outline"),
    ("AzulHistorial.copy(alpha = 0.35f)", "MaterialTheme.colorScheme.outline"),
    ("AzulHistorial", "MaterialTheme.colorScheme.onSurface"),
    ("CelesteHistorial", "MaterialTheme.colorScheme.secondary"),
    ("Color(0xFFE8F1FA)", "MaterialTheme.colorScheme.primaryContainer"),
    ("Color(0xFFB7C5D6)", "MaterialTheme.colorScheme.outline"),
    ("Color(0xFF6881A5)", "MaterialTheme.colorScheme.onSurfaceVariant"),
]
for old, new in repls:
    c = t.count(old)
    if c == 0:
        raise SystemExit(f"historial missing {old}")
    t = t.replace(old, new)
    print(f"  historial {c} x {old[:48]}")
for token in ["FondoHistorial", "AzulHistorial", "CelesteHistorial", "Color.White"]:
    if token in t:
        raise SystemExit(f"historial leftover {token}")
p.write_text(t, encoding="utf-8", newline="\n")
print("historial ok")

# --- Admin hub ---
p = root / "features/admin/ui/AdministracionHubScreen.kt"
t = p.read_text(encoding="utf-8")
old = """private val Navy = Color(0xFF12285F)
private val Teal = Color(0xFF007E98)
private val Bg = Color(0xFFF0F5FA)
private val Mute = Color(0xFF718096)
"""
new = "private val Teal = Color(0xFF007E98)\n"
if old not in t:
    raise SystemExit("hub constants missing")
t = t.replace(old, new, 1)
for token, repl in [
    ("Navy", "MaterialTheme.colorScheme.onSurface"),
    ("Bg", "MaterialTheme.colorScheme.background"),
    ("Mute", "MaterialTheme.colorScheme.onSurfaceVariant"),
    ("Color.White", "MaterialTheme.colorScheme.surface"),
    ("Color(0xFF4A5568)", "MaterialTheme.colorScheme.onSurfaceVariant"),
]:
    c = t.count(token)
    if c == 0:
        raise SystemExit(f"hub missing {token}")
    t = t.replace(token, repl)
    print(f"  hub {c} x {token}")
for token in ["Navy", "Mute", "Color.White", "0xFFF0", "0xFF4A5568"]:
    if token in t:
        raise SystemExit(f"hub leftover {token}")
if " Bg" in t or "(Bg)" in t or "= Bg" in t:
    raise SystemExit("hub leftover Bg")
p.write_text(t, encoding="utf-8", newline="\n")
print("hub ok")

# --- Suscripciones ---
p = root / "features/admin/ui/SuscripcionesAdminScreens.kt"
t = p.read_text(encoding="utf-8")
old = """private val Navy = Color(0xFF0B1F33)
private val Teal = Color(0xFF0D9488)
private val Blue = Color(0xFF1D4E89)
private val Bg = Color(0xFFF4F7FB)
private val Mute = Color(0xFF5B6B7C)
private val Danger = Color(0xFFC53030)
"""
new = """private val Teal = Color(0xFF0D9488)
private val Danger = Color(0xFFC53030)
"""
if old not in t:
    raise SystemExit("suscripciones constants missing")
t = t.replace(old, new, 1)
for token, repl in [
    ("Navy", "MaterialTheme.colorScheme.onSurface"),
    ("Mute", "MaterialTheme.colorScheme.onSurfaceVariant"),
    ("Bg", "MaterialTheme.colorScheme.background"),
    ("color = Blue", "color = MaterialTheme.colorScheme.primary"),
    ("color = Color.White", "color = MaterialTheme.colorScheme.surface"),
    ("Color(0xFFF4F7FB)", "MaterialTheme.colorScheme.surfaceVariant"),
    ("Color(0xFFE8F6F4)", "MaterialTheme.colorScheme.secondaryContainer"),
    ("Color(0xFFE8EEF5)", "MaterialTheme.colorScheme.primaryContainer"),
]:
    c = t.count(token)
    if c == 0:
        raise SystemExit(f"suscripciones missing {token}")
    t = t.replace(token, repl)
    print(f"  sus {c} x {token}")
for token in ["Navy", "Mute", "color = Blue", "Color.White", "0xFFF4", "0xFFE8"]:
    if token in t:
        raise SystemExit(f"suscripciones leftover {token}")
if " Bg" in t or "(Bg)" in t or "= Bg" in t:
    raise SystemExit("suscripciones leftover Bg")
p.write_text(t, encoding="utf-8", newline="\n")
print("suscripciones ok")
