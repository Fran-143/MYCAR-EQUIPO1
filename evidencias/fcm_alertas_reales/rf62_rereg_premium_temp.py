"""Re-registro QAC303 con cupo temporal Premium (cuenta QA). No altera límites del producto."""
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
cur.execute("SELECT id_plan, codigo, max_vehiculos_registrados FROM mycar.plan ORDER BY 1")
planes = {r[1]: r for r in cur.fetchall()}
print("planes", planes)
cur.execute("SELECT id_plan FROM mycar.suscripcion WHERE id_usuario=19")
plan_antes = cur.fetchone()[0]
print("plan_antes", plan_antes)
premium_id = planes["PREMIUM"][0]
cur.execute("UPDATE mycar.suscripcion SET id_plan=%s WHERE id_usuario=19", (premium_id,))
c.commit()
print("plan_tmp", premium_id)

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
token = login["accessToken"]
st, cupo = api("GET", "/api/v1/vehiculos/cupo-registro", token)
print("cupo", cupo)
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
id_nuevo = None
if isinstance(reg, dict):
    id_nuevo = reg.get("idVehiculo") or (reg.get("vehiculo") or {}).get("idVehiculo")

# Restaurar plan Free original
cur.execute("UPDATE mycar.suscripcion SET id_plan=%s WHERE id_usuario=19", (plan_antes,))
c.commit()
print("plan_restaurado", plan_antes)

# Verificar limpieza del nuevo registro
if id_nuevo:
    cur.execute("SELECT count(*) FROM mycar.alerta WHERE id_vehiculo=%s", (id_nuevo,))
    print("alertas_nuevo", cur.fetchone()[0])
    cur.execute("SELECT count(*) FROM mycar.notificacion WHERE id_vehiculo=%s", (id_nuevo,))
    print("notifs_nuevo", cur.fetchone()[0])
    cur.execute("SELECT count(*) FROM mycar.mantenimiento WHERE id_vehiculo=%s", (id_nuevo,))
    print("mant_nuevo", cur.fetchone()[0])
    cur.execute("SELECT count(*) FROM mycar.soat WHERE id_vehiculo=%s", (id_nuevo,))
    print("soat_nuevo", cur.fetchone()[0])
    cur.execute("SELECT count(*) FROM mycar.config_recordatorio_km WHERE id_vehiculo=%s", (id_nuevo,))
    print("rf43_nuevo", cur.fetchone()[0])
    cur.execute(
        """
        SELECT valor_km FROM mycar.lectura_kilometraje
        WHERE id_vehiculo=%s ORDER BY id_lectura_km
        """,
        (id_nuevo,),
    )
    print("lecturas_nuevo", cur.fetchall())
    # viejo 15 sigue eliminado sin datos
    cur.execute("SELECT COALESCE(estado_registro,'VIGENTE') FROM mycar.vehiculo WHERE id_vehiculo=15")
    print("estado_15", cur.fetchone())
    cur.execute("SELECT count(*) FROM mycar.alerta WHERE id_vehiculo=15")
    print("alertas_15", cur.fetchone()[0])

c.close()
Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\evidencias\fcm_alertas_reales\rf62_rereg_result.json").write_text(
    json.dumps({"cupo": cupo, "status": st, "reg": reg, "idNuevo": id_nuevo}, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
