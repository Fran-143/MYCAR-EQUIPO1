"""Diagnostico notificaciones QA (sin imprimir secretos)."""
from __future__ import annotations
import sys
from pathlib import Path
import psycopg2

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / ".env.neon"

def load_env(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip()
    return out

def main() -> int:
    env = load_env(ENV)
    url = env["SPRING_DATASOURCE_URL"]
    if url.startswith("jdbc:"):
        url = url[len("jdbc:") :]
    conn = psycopg2.connect(url, user=env["SPRING_DATASOURCE_USERNAME"], password=env["SPRING_DATASOURCE_PASSWORD"])
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id_usuario FROM mycar.usuario WHERE lower(correo)=lower(%s)",
                        ("usuario.pruebas.mycar@example.com",))
            row = cur.fetchone()
            if not row:
                print("NO_USER")
                return 2
            uid = row[0]
            print(f"uid={uid}")
            cur.execute("""
                SELECT estado_gestion, leida, count(*)
                FROM mycar.notificacion WHERE id_usuario=%s
                GROUP BY 1,2 ORDER BY 1,2
            """, (uid,))
            for r in cur.fetchall():
                print(f"grp gest={r[0]} leida={r[1]} n={r[2]}")
            cur.execute("""
                SELECT count(*) FROM mycar.notificacion
                WHERE id_usuario=%s AND estado_gestion='PENDIENTE'
            """, (uid,))
            print("pend=", cur.fetchone()[0])
            cur.execute("""
                SELECT count(*) FROM mycar.notificacion
                WHERE id_usuario=%s AND leida=FALSE AND estado_gestion='PENDIENTE'
            """, (uid,))
            print("noLeidasPend=", cur.fetchone()[0])
            cur.execute("""
                SELECT count(*) FROM mycar.notificacion WHERE id_usuario=%s AND leida=TRUE
            """, (uid,))
            print("leidas=", cur.fetchone()[0])
            # Simulate listar boolean params like JDBC might
            cur.execute("""
                SELECT n.id_notificacion, n.categoria, n.estado_gestion, n.leida, n.titulo, n.id_alerta,
                       a.estado AS estado_alerta
                FROM mycar.notificacion n
                LEFT JOIN mycar.alerta a ON a.id_alerta = n.id_alerta
                WHERE n.id_usuario = %s
                  AND n.estado_gestion = 'PENDIENTE'
                  AND (%s OR n.categoria = %s)
                  AND (%s OR n.leida = %s)
                ORDER BY n.fecha_emision_utc DESC
                LIMIT 20
            """, (uid, True, "", True, False))
            rows = cur.fetchall()
            print(f"list_sim_n={len(rows)}")
            for r in rows[:10]:
                print(f"  id={r[0]} cat={r[1]} gest={r[2]} leida={r[3]} alerta={r[5]} estA={r[6]} titulo={r[4][:40] if r[4] else ''}")
            # orphans / inactive vehicles
            cur.execute("""
                SELECT n.id_notificacion, n.categoria, n.estado_gestion, n.leida, n.id_alerta, n.id_vehiculo,
                       a.estado, v.estado_vehiculo
                FROM mycar.notificacion n
                LEFT JOIN mycar.alerta a ON a.id_alerta=n.id_alerta
                LEFT JOIN mycar.vehiculo v ON v.id_vehiculo=n.id_vehiculo
                WHERE n.id_usuario=%s AND n.estado_gestion='PENDIENTE'
                ORDER BY n.id_notificacion
            """, (uid,))
            for r in cur.fetchall():
                print(f"pend_row id={r[0]} cat={r[1]} leida={r[3]} idA={r[4]} idV={r[5]} alerta={r[6]} veh={r[7]}")
        return 0
    finally:
        conn.close()

if __name__ == "__main__":
    raise SystemExit(main())
