"""Inserta alerta CAMBIO_ACEITE POR_TIEMPO DIAS en Neon QA (post V52). No imprime secretos."""
from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / ".env.neon"


def load_env(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if not s or s.startswith("#") or "=" not in s:
            continue
        k, v = s.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def firma(id_tipo: int, criterio: str, fecha_obj: str, km_obj: int | None, servicio: str) -> str:
    sep = "\x1f"
    null = "\x00"
    canon = (
        "1"
        + sep
        + str(id_tipo)
        + sep
        + criterio
        + sep
        + (null if fecha_obj is None else fecha_obj)
        + sep
        + (null if km_obj is None else str(km_obj))
        + sep
        + ("" if servicio is None else servicio)
    )
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def main() -> int:
    if not ENV.exists():
        print("FALTA_ENV", file=sys.stderr)
        return 2
    env = load_env(ENV)
    url = env.get("SPRING_DATASOURCE_URL", "")
    user = env.get("SPRING_DATASOURCE_USERNAME", "")
    password = env.get("SPRING_DATASOURCE_PASSWORD", "")
    # jdbc:postgresql://host/db?sslmode=require -> postgresql://
    if url.startswith("jdbc:"):
        url = url[len("jdbc:") :]
    conn = psycopg2.connect(url, user=user, password=password)
    conn.autocommit = False
    id_veh = 13
    id_ref = 35
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id_tipo_mantenimiento FROM mycar.tipo_mantenimiento
                WHERE codigo = 'CAMBIO_ACEITE' AND activo
                """
            )
            id_tipo = cur.fetchone()[0]
            cur.execute(
                """
                SELECT fecha_servicio::text, km_servicio
                FROM mycar.mantenimiento
                WHERE id_mantenimiento = %s AND id_vehiculo = %s AND estado = 'REALIZADO'
                """,
                (id_ref, id_veh),
            )
            row = cur.fetchone()
            if not row:
                print("SIN_REF")
                return 3
            fecha_base, km_serv = row[0][:10], row[1]
            cur.execute(
                "SELECT (clock_timestamp() AT TIME ZONE 'America/Lima')::date::text"
            )
            hoy = cur.fetchone()[0]
            # +1 dia; si no es futuro, +2
            cur.execute(
                "SELECT (%s::date + make_interval(days => 1))::date::text",
                (fecha_base,),
            )
            fecha_obj = cur.fetchone()[0]
            cant = 1
            if fecha_obj <= hoy:
                cant = 2
                cur.execute(
                    "SELECT (%s::date + make_interval(days => %s))::date::text",
                    (fecha_base, cant),
                )
                fecha_obj = cur.fetchone()[0]
            fir = firma(id_tipo, "POR_TIEMPO", fecha_obj, None, "")
            cur.execute(
                """
                SELECT mycar.calcular_estado_alerta(
                    'POR_TIEMPO'::varchar, %s::date, %s::date,
                    NULL::integer, NULL::integer,
                    COALESCE(
                        (SELECT valor_km::integer FROM mycar.lectura_kilometraje
                         WHERE id_vehiculo = %s
                         ORDER BY fecha_lectura_utc DESC, id_lectura_km DESC LIMIT 1), 0)::integer
                )
                """,
                (fecha_obj, hoy, id_veh),
            )
            estado = cur.fetchone()[0]
            print(
                f"PLAN tipo={id_tipo} base={fecha_base} dias={cant} obj={fecha_obj} estado={estado} hoy={hoy}"
            )
            cur.execute(
                """
                INSERT INTO mycar.alerta(
                    id_vehiculo, id_tipo_mantenimiento, criterio, origen_calculo, servicio_otro,
                    unidad_tiempo, cantidad_tiempo, fecha_base, fecha_objetivo,
                    km_base, intervalo_km, km_objetivo, estado, firma_equivalencia,
                    id_mantenimiento_referencia)
                VALUES (
                    %s, %s, 'POR_TIEMPO', 'DESDE_MANTENIMIENTO', NULL,
                    'DIAS', %s, %s::date, %s::date,
                    NULL, NULL, NULL, %s, %s,
                    %s)
                RETURNING id_alerta
                """,
                (id_veh, id_tipo, cant, fecha_base, fecha_obj, estado, fir, id_ref),
            )
            id_alerta = cur.fetchone()[0]
            cur.execute(
                """
                INSERT INTO mycar.historial_alerta(id_alerta, estado_nuevo, motivo, version_destino)
                VALUES (%s, %s, 'INICIAL_RF22', 0)
                """,
                (id_alerta, estado),
            )
            # aviso interno si existe funcion/servicio — best effort via sync
            try:
                cur.execute(
                    "SELECT mycar.sincronizar_alertas_vehiculo(%s, (SELECT id_usuario FROM mycar.vehiculo WHERE id_vehiculo=%s))",
                    (id_veh, id_veh),
                )
                sync_n = cur.fetchone()[0]
            except Exception as ex:
                sync_n = f"skip:{type(ex).__name__}"
            conn.commit()
            print(f"OK idAlerta={id_alerta} sync={sync_n}")
            return 0
    except Exception as ex:
        conn.rollback()
        print(f"FAIL {type(ex).__name__}: {ex}")
        return 1
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
