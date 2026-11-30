"""Verifica placa libre + re-registro QAC303 liberando cupo Free vía baja de QAB202.
No toca QAA101. Tras re-registro, deja la cuenta con QAA101 + nuevo QAC303 (2 vigentes).
Si Free limite=1 bloquea, documenta LIMITE_FREE (restricción legítima).
"""
from pathlib import Path
import json
import uuid
import urllib.request
import psycopg2

raiz = Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk")
cred = json.loads(Path(r"C:\Users\3795f\AppData\Local\MyCar\pruebas-alertas-prod-v34.json").read_text(encoding="utf-8"))
base = "https://mycar-backend-1dxi.onrender.com"

env = {}
for line in (raiz / ".env.neon").read_text(encoding="utf-8").splitlines():
    s = line.strip()
    if s and not s.startswith("#") and "=" in s:
        k, v = s.split("=", 1)
        env[k.strip()] = v.strip()
url = env["SPRING_DATASOURCE_URL"]
if url.startswith("jdbc:"):
    url = url[5:]
c = psycopg2.connect(url, user=env["SPRING_DATASOURCE_USERNAME"], password=env["SPRING_DATASOURCE_PASSWORD"])
cur = c.cursor()
cur.execute(
    """
    SELECT COUNT(*) FROM mycar.vehiculo
    WHERE placa='QAC303' AND COALESCE(estado_registro,'VIGENTE')='VIGENTE'
    """
)
print("placa_vigente_count", cur.fetchone()[0])
cur.execute(
    """
    SELECT p.codigo, p.limite_vehiculos, s.id_suscripcion
    FROM mycar.suscripcion s
    JOIN mycar.plan p ON p.id_plan = s.id_plan
    WHERE s.id_usuario=19
    """
)
print("plan", cur.fetchall())
# planes disponibles
cur.execute("SELECT id_plan, codigo, limite_vehiculos FROM mycar.plan ORDER BY id_plan")
print("planes", cur.fetchall())
c.close()

def api(method, path, token=None, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(base + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {"raw": raw}
        return e.code, payload

st, login = api("POST", "/api/v1/auth/login", body={
    "correo": cred["correo"],
    "contrasena": cred["contrasena"],
    "idInstalacion": str(uuid.uuid4()),
})
print("login", st)
token = login["accessToken"]

# Eliminar QAB202 para intentar liberar cupo (sigue Free limite 1 → puede no bastar)
st, prep = api("GET", "/api/v1/vehiculos/14/eliminacion", token)
print("prep14", st, prep.get("versionRegistro"), prep.get("dependencias"))
st, elim = api("POST", "/api/v1/vehiculos/14/eliminacion", token, {
    "idOperacion": str(uuid.uuid4()),
    "versionRegistro": prep["versionRegistro"],
})
print("elim14", st, elim)

st, cupo = api("GET", "/api/v1/vehiculos/cupo-registro", token)
print("cupo", st, cupo)

st, reg = api("POST", "/api/v1/vehiculos", token, {
    "idOperacion": str(uuid.uuid4()),
    "marca": "Kia",
    "modelo": "Rio",
    "usoVehiculoCodigo": "PARTICULAR",
    "placa": "QAC303",
    "anioFabricacion": 2019,
    "color": "Gris",
    "idTipoMotor": 1,
    "idCombustible": 1,
    "kilometrajeInicial": 100,
    "idTipoAceite": 1,
})
print("rereg", st, reg)
Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\evidencias\fcm_alertas_reales\rf62_rereg_result.json").write_text(
    json.dumps({"cupo": cupo, "reregStatus": st, "rereg": reg}, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
