"""Espera a que Render deje de activar Premium al instante (activacion-inmediata=false)."""
from __future__ import annotations

import json
import time
import urllib.request
from pathlib import Path

import psycopg2

BASE = "https://mycar-backend-1dxi.onrender.com"
CRED = Path.home() / "AppData/Local/MyCar/usuario-demo-planes.json"
ENV = Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon")
UID = 33


def load_env():
    env = {}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        env[k.strip()] = v.strip().strip('"').strip("'")
    url = env.get("SPRING_DATASOURCE_URL") or env.get("DATABASE_URL")
    if url and url.startswith("jdbc:"):
        url = url[5:]
    return url, env["SPRING_DATASOURCE_USERNAME"], env["SPRING_DATASOURCE_PASSWORD"]


def db():
    url, user, pwd = load_env()
    return psycopg2.connect(url, user=user, password=pwd)


def reset_demo():
    c = db()
    cur = c.cursor()
    cur.execute(
        """
        UPDATE mycar.suscripcion s SET estado='VENCIDA', fin_utc=clock_timestamp()
        FROM mycar.plan p
        WHERE s.id_plan=p.id_plan AND s.id_usuario=%s AND s.estado='ACTIVA' AND p.codigo='PREMIUM'
        """,
        (UID,),
    )
    cur.execute(
        """
        INSERT INTO mycar.suscripcion(id_usuario, id_plan, origen, modalidad, estado, inicio_utc)
        SELECT %s, 1, 'REGISTRO', 'FREE', 'ACTIVA', clock_timestamp()
        WHERE NOT EXISTS (
          SELECT 1 FROM mycar.suscripcion s JOIN mycar.plan p ON p.id_plan=s.id_plan
          WHERE s.id_usuario=%s AND s.estado='ACTIVA' AND p.codigo='FREE'
        )
        """,
        (UID, UID),
    )
    cur.execute(
        """
        UPDATE mycar.solicitud_suscripcion
           SET estado='CANCELADA', decidido_utc=clock_timestamp()
         WHERE id_usuario=%s AND estado IN ('PENDIENTE_PAGO','PENDIENTE_APROBACION')
        """,
        (UID,),
    )
    c.commit()
    c.close()


def http_json(method: str, path: str, token: str | None = None, body: dict | None = None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def login():
    cred = json.loads(CRED.read_text(encoding="utf-8"))
    import uuid

    out = http_json(
        "POST",
        "/api/v1/auth/login",
        body={
            "correo": cred["correo"],
            "contrasena": cred["contrasena"],
            "idInstalacion": str(uuid.uuid4()),
        },
    )
    return out["accessToken"]


def main():
    for i in range(1, 36):
        try:
            health = http_json("GET", "/actuator/health")
            print(f"[{i}] health={health.get('status')}")
            if health.get("status") != "UP":
                time.sleep(20)
                continue
            reset_demo()
            token = login()
            sol = http_json("POST", "/api/v1/suscripciones/solicitudes/pago-simulado", token, {})
            mia = http_json("GET", "/api/v1/suscripciones/mia", token)
            print(f"[{i}] sol={sol.get('estado')} plan={mia.get('planCodigo')}")
            if sol.get("estado") == "PENDIENTE_APROBACION" and mia.get("planCodigo") == "FREE":
                print("DEPLOY_OK_APPROVAL_FLOW")
                reset_demo()
                return 0
            if mia.get("planCodigo") == "PREMIUM":
                print("STILL_IMMEDIATE")
                reset_demo()
        except Exception as e:
            print(f"[{i}] err {e}")
        time.sleep(20)
    print("TIMEOUT")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
