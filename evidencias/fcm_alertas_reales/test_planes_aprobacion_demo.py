"""E2E planes en usuario.demo: solicitud→aprobación/rechazo, prueba 1x, pago Nx, apagar plan."""
from __future__ import annotations

import json
import uuid
import urllib.error
import urllib.request
from pathlib import Path

import psycopg2

BASE = "https://mycar-backend-1dxi.onrender.com"
CRED = Path.home() / "AppData/Local/MyCar/usuario-demo-planes.json"
ENV = Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk\.env.neon")
UID = 33
pass_n = 0
fail_n = 0


def ok(tid: str, msg: str):
    global pass_n
    pass_n += 1
    print(f"PASS {tid} — {msg}")


def bad(tid: str, msg: str):
    global fail_n
    fail_n += 1
    print(f"FAIL {tid} — {msg}")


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


def http_json(method: str, path: str, token: str | None = None, body: dict | None = None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="ignore")
        raise RuntimeError(f"HTTP {e.code}: {detail}") from e


def login() -> str:
    cred = json.loads(CRED.read_text(encoding="utf-8"))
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


def reset_clean():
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
    cur.execute("DELETE FROM mycar.solicitud_suscripcion WHERE id_usuario=%s", (UID,))
    cur.execute("DELETE FROM mycar.suscripcion_evento WHERE id_usuario=%s", (UID,))
    c.commit()
    c.close()


def aprobar(codigo: str):
    c = db()
    cur = c.cursor()
    cur.execute(
        "SELECT id_solicitud, id_usuario, id_plan, modalidad, version_fila FROM mycar.solicitud_suscripcion WHERE codigo=%s FOR UPDATE",
        (codigo,),
    )
    sol = cur.fetchone()
    if not sol:
        c.close()
        raise RuntimeError(f"solicitud {codigo} no encontrada")
    id_sol, id_user, id_plan, modalidad, _ver = sol
    # Una sola ACTIVA por usuario (uq_suscripcion_activa_usuario): vencer FREE/PREMIUM actual.
    cur.execute(
        """
        UPDATE mycar.suscripcion
           SET estado='VENCIDA', fin_utc=COALESCE(fin_utc, clock_timestamp())
         WHERE id_usuario=%s AND estado='ACTIVA'
        """,
        (id_user,),
    )
    days = 14 if modalidad == "PRUEBA_GRATUITA" else 30
    cur.execute(
        """
        INSERT INTO mycar.suscripcion(id_usuario, id_plan, origen, modalidad, estado, inicio_utc, fin_utc)
        VALUES (%s, %s, 'SANDBOX_LOCAL', %s, 'ACTIVA', clock_timestamp(), clock_timestamp() + (%s || ' days')::interval)
        RETURNING id_suscripcion
        """,
        (id_user, id_plan, modalidad, days),
    )
    id_nueva = cur.fetchone()[0]
    cur.execute(
        """
        UPDATE mycar.solicitud_suscripcion
           SET estado='APROBADA', decidido_utc=clock_timestamp(),
               id_suscripcion_resultado=%s, version_fila=version_fila+1
         WHERE id_solicitud=%s
        """,
        (id_nueva, id_sol),
    )
    cur.execute(
        """
        INSERT INTO mycar.suscripcion_evento(id_usuario, id_suscripcion, tipo_evento, detalle)
        VALUES (%s, %s, 'PREMIUM_ACTIVADO', %s)
        """,
        (id_user, id_nueva, f"modalidad={modalidad};codigo={codigo}"),
    )
    c.commit()
    c.close()


def rechazar(codigo: str, motivo: str):
    c = db()
    cur = c.cursor()
    cur.execute(
        """
        UPDATE mycar.solicitud_suscripcion
           SET estado='RECHAZADA', motivo_rechazo=%s, decidido_utc=clock_timestamp(),
               version_fila=version_fila+1
         WHERE codigo=%s AND estado='PENDIENTE_APROBACION'
        """,
        (motivo, codigo),
    )
    c.commit()
    c.close()


def apagar(id_usuario: int):
    c = db()
    cur = c.cursor()
    cur.execute(
        """
        UPDATE mycar.suscripcion s SET estado='VENCIDA', fin_utc=COALESCE(s.fin_utc, clock_timestamp())
        FROM mycar.plan p
        WHERE s.id_plan=p.id_plan AND s.id_usuario=%s AND s.estado='ACTIVA' AND p.codigo='PREMIUM'
        """,
        (id_usuario,),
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
        (id_usuario, id_usuario),
    )
    cur.execute(
        """
        INSERT INTO mycar.suscripcion_evento(id_usuario, tipo_evento, detalle)
        VALUES (%s, 'PREMIUM_CANCELADO_ADMIN', 'motivo=E2E apagar plan')
        """,
        (id_usuario,),
    )
    c.commit()
    c.close()


def puede_cancelar(id_usuario: int) -> tuple[str, bool]:
    c = db()
    cur = c.cursor()
    cur.execute(
        """
        SELECT p.codigo,
               (p.codigo='PREMIUM' AND s.modalidad IN ('PRUEBA_GRATUITA','PAGO_SANDBOX')) AS puede
          FROM mycar.suscripcion s JOIN mycar.plan p ON p.id_plan=s.id_plan
         WHERE s.id_usuario=%s AND s.estado='ACTIVA'
         ORDER BY s.inicio_utc DESC, s.id_suscripcion DESC LIMIT 1
        """,
        (id_usuario,),
    )
    row = cur.fetchone()
    c.close()
    if not row:
        return ("NONE", False)
    return (row[0], bool(row[1]))


def main():
    reset_clean()
    token = login()
    print("LOGIN_OK usuario.demo@mycar.test")

    mia = http_json("GET", "/api/v1/suscripciones/mia", token)
    if (
        mia.get("planCodigo") == "FREE"
        and mia.get("puedeSolicitarPruebaGratuita") is True
        and mia.get("puedeContratarSandbox") is True
    ):
        ok("T1", "FREE; prueba y pago disponibles")
    else:
        bad(
            "T1",
            f"plan={mia.get('planCodigo')} prueba={mia.get('puedeSolicitarPruebaGratuita')} "
            f"pago={mia.get('puedeContratarSandbox')} motivo={mia.get('motivoNoPruebaGratuita')}",
        )

    codigo_prueba = None
    try:
        sol = http_json("POST", "/api/v1/suscripciones/solicitudes/prueba-gratuita", token, {})
        mia2 = http_json("GET", "/api/v1/suscripciones/mia", token)
        if sol.get("estado") == "PENDIENTE_APROBACION" and mia2.get("planCodigo") == "FREE":
            ok("T2", f"Prueba {sol.get('codigo')} pendiente; plan FREE")
            codigo_prueba = sol.get("codigo")
        else:
            bad("T2", f"estado={sol.get('estado')} plan={mia2.get('planCodigo')}")
    except Exception as e:
        bad("T2", str(e))

    try:
        http_json("POST", "/api/v1/suscripciones/solicitudes/prueba-gratuita", token, {})
        bad("T3", "Segunda prueba no debió aceptar")
    except Exception:
        ok("T3", "Segunda prueba bloqueada")

    if codigo_prueba:
        rechazar(codigo_prueba, "E2E rechazo prueba")
        token = login()
        mia_r = http_json("GET", "/api/v1/suscripciones/mia", token)
        if mia_r.get("planCodigo") == "FREE" and mia_r.get("puedeSolicitarPruebaGratuita") is False:
            ok("T4", "Rechazo OK; prueba única consumida")
        else:
            bad(
                "T4",
                f"plan={mia_r.get('planCodigo')} puedePrueba={mia_r.get('puedeSolicitarPruebaGratuita')} "
                f"motivo={mia_r.get('motivoNoPruebaGratuita')}",
            )
    else:
        bad("T4", "sin codigo")

    codigo_pago = None
    try:
        sol_p = http_json("POST", "/api/v1/suscripciones/solicitudes/pago-simulado", token, {})
        mia_p = http_json("GET", "/api/v1/suscripciones/mia", token)
        if sol_p.get("estado") == "PENDIENTE_APROBACION" and mia_p.get("planCodigo") == "FREE":
            ok("T5", f"Pago sim {sol_p.get('codigo')} pendiente; FREE")
            codigo_pago = sol_p.get("codigo")
        else:
            bad("T5", f"estado={sol_p.get('estado')} plan={mia_p.get('planCodigo')}")
    except Exception as e:
        bad("T5", str(e))

    if codigo_pago:
        aprobar(codigo_pago)
        token = login()
        mia_a = http_json("GET", "/api/v1/suscripciones/mia", token)
        plan_c, puede = puede_cancelar(UID)
        if mia_a.get("planCodigo") == "PREMIUM" and mia_a.get("estadoSuscripcionUi") == "PREMIUM_SANDBOX_ACTIVA":
            ok(
                "T6",
                f"Premium sandbox; cupo={mia_a.get('vehiculosRegistrados')}/{mia_a.get('maxVehiculosRegistrados')}",
            )
        else:
            bad("T6", f"plan={mia_a.get('planCodigo')} ui={mia_a.get('estadoSuscripcionUi')}")
        if puede:
            ok("T6b", "puedeCancelarAdmin=true mientras Premium")
        else:
            bad("T6b", f"plan={plan_c} puede={puede}")
    else:
        bad("T6", "sin codigo pago")

    apagar(UID)
    token = login()
    mia_f = http_json("GET", "/api/v1/suscripciones/mia", token)
    plan_c2, puede2 = puede_cancelar(UID)
    if mia_f.get("planCodigo") == "FREE":
        ok("T7", f"Apagar plan → FREE; aviso={mia_f.get('avisoUsuario')}")
    else:
        bad("T7", f"plan={mia_f.get('planCodigo')}")
    if not puede2 and plan_c2 == "FREE":
        ok("T7b", "puedeCancelarAdmin=false en FREE (Apagar plan oculto)")
    else:
        bad("T7b", f"plan={plan_c2} puede={puede2}")
    if mia_f.get("puedeContratarSandbox") is True:
        ok("T7c", "Pago simulado nuevamente disponible")
    else:
        bad("T7c", str(mia_f.get("motivoNoSandbox")))
    if mia_f.get("puedeSolicitarPruebaGratuita") is False:
        ok("T7d", "Prueba sigue bloqueada (solo 1 vez)")
    else:
        bad("T7d", "prueba aún disponible")

    try:
        sol2 = http_json("POST", "/api/v1/suscripciones/solicitudes/pago-simulado", token, {})
        aprobar(sol2["codigo"])
        token = login()
        mia8 = http_json("GET", "/api/v1/suscripciones/mia", token)
        if mia8.get("planCodigo") == "PREMIUM":
            ok("T8", "Segundo pago simulado aprobado (múltiples veces OK)")
        else:
            bad("T8", f"plan={mia8.get('planCodigo')}")
        cupo = http_json("GET", "/api/v1/vehiculos/cupo-registro", token)
        max_reg = cupo.get("maxRegistrados") or mia8.get("maxVehiculosRegistrados")
        if max_reg == 20:
            ok("T9", "Restricción Premium cupo 20 aplicada")
        else:
            bad("T9", json.dumps(cupo, ensure_ascii=False))
    except Exception as e:
        bad("T8", str(e))

    apagar(UID)
    c = db()
    cur = c.cursor()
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

    print(f"\nRESULTADO pass={pass_n} fail={fail_n}")
    return 0 if fail_n == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
