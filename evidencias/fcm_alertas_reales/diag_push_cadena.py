"""Diagnóstico cadena push (sin secretos)."""
from pathlib import Path
import psycopg2

raiz = Path(r"C:\Proyectos\MyCarEquipo1-talleres-apk")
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
    SELECT column_name FROM information_schema.columns
    WHERE table_schema='mycar' AND table_name='preferencia_notificacion'
    ORDER BY ordinal_position
    """
)
print("pref cols", [r[0] for r in cur.fetchall()])

cur.execute(
    """
    SELECT u.id_usuario, left(u.correo, 40),
           p.mantenimiento_on, p.soat_on, p.kilometraje_on, p.permiso_dispositivo
    FROM mycar.usuario u
    LEFT JOIN mycar.preferencia_notificacion p ON p.id_usuario = u.id_usuario
    WHERE u.id_usuario = 19 OR u.estado_cuenta = 'ACTIVA'
    ORDER BY u.id_usuario
    LIMIT 30
    """
)
print("\n=== PREFERENCIAS RF48 ===")
for r in cur.fetchall():
    print(r)

cur.execute(
    """
    SELECT d.id_usuario, d.activo, left(d.token, 12)||'…' AS token_pref,
           d.actualizado_utc, d.proveedor
    FROM mycar.dispositivo_push d
    ORDER BY d.actualizado_utc DESC NULLS LAST
    LIMIT 20
    """
)
print("\n=== DISPOSITIVOS ===")
for r in cur.fetchall():
    print(r)

cur.execute(
    """
    SELECT a.id_alerta, a.id_vehiculo, a.categoria, a.estado,
           a.fecha_objetivo::text, a.fecha_estado_utc,
           v.placa, COALESCE(v.estado_registro,'VIGENTE') AS reg,
           v.id_usuario,
           c.estado_ciclo, c.fecha_ultimo_envio_lima::text, c.motivo_ultimo
    FROM mycar.alerta a
    JOIN mycar.vehiculo v ON v.id_vehiculo = a.id_vehiculo
    LEFT JOIN mycar.alerta_push_control c ON c.id_alerta = a.id_alerta
    WHERE a.estado IN ('PROXIMA','PENDIENTE','VENCIDA')
      AND COALESCE(v.estado_registro,'VIGENTE') = 'VIGENTE'
    ORDER BY a.fecha_estado_utc DESC NULLS LAST
    LIMIT 30
    """
)
print("\n=== ALERTAS ACTIVAS + CONTROL ===")
for r in cur.fetchall():
    print(r)

cur.execute(
    """
    SELECT id_outbox, id_usuario, id_alerta, categoria, estado, intentos,
           left(coalesce(ultimo_error,''), 100) AS err,
           left(clave_idempotencia, 70) AS clave,
           creado_utc, actualizado_utc
    FROM mycar.outbox_push
    ORDER BY id_outbox DESC
    LIMIT 40
    """
)
print("\n=== OUTBOX RECIENTE ===")
for r in cur.fetchall():
    print(r)

cur.execute("SELECT estado, COUNT(*) FROM mycar.outbox_push GROUP BY 1 ORDER BY 1")
print("\n=== OUTBOX POR ESTADO ===")
for r in cur.fetchall():
    print(r)

# notificaciones internas recientes usuario 19
cur.execute(
    """
    SELECT id_notificacion, categoria, estado_gestion, leida, left(titulo,40), fecha_emision_utc
    FROM mycar.notificacion
    WHERE id_usuario = 19
    ORDER BY id_notificacion DESC
    LIMIT 15
    """
)
print("\n=== NOTIF INTERNAS u19 ===")
for r in cur.fetchall():
    print(r)

c.close()
