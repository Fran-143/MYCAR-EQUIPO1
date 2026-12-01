# -*- coding: utf-8 -*-
"""Regenera MATRIZ_MONITOREO_FINAL.csv escaneando OperacionCriticaLogger en backend."""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JAVA_ROOT = ROOT / "backend" / "src" / "main" / "java"
OUT = Path(__file__).resolve().parent / "MATRIZ_MONITOREO_FINAL.csv"

CALL_RE = re.compile(
    r'OperacionCriticaLogger\.(info|warn|error|critical)\s*\(\s*"([^"]+)"\s*,\s*"([^"]+)"\s*,\s*"([^"]+)"',
    re.MULTILINE,
)
METHOD_RE = re.compile(
    r"(?:public|private|protected)\s+[\w<>,\s\[\]]+\s+(\w+)\s*\([^;]*\)\s*\{"
)

HEADER = [
    "RF",
    "Componente",
    "OperacionInterna",
    "OperacionCritica",
    "Clase",
    "Metodo",
    "Archivo",
    "Severidad",
    "Timestamp",
    "Origen",
    "Mensaje",
    "Identificador",
    "ProteccionDatos",
    "Evidencia",
    "Estado",
]

SOLO_LECTURA = [
    ("RF09", "vehiculos", "consultar vehículos", "Listado/consulta sin mutación"),
    ("RF10", "vehiculos", "detalle vehículo", "GET detalle"),
    ("RF15", "vehiculos", "historial kilometraje", "Consulta lecturas"),
    ("RF18", "mantenimiento", "historial mantenimiento", "Consulta historial"),
    ("RF19", "mantenimiento", "detalle mantenimiento", "Consulta detalle"),
    ("RF25", "historial", "historial integral", "Consulta agregada"),
    ("RF28", "planes", "consultar planes", "Consulta catálogo planes"),
    ("RF30", "planes", "estado suscripción", "Consulta estado"),
    ("RF52", "licencia", "consultar licencia", "Consulta sin mutación"),
    ("RF55", "tive", "consultar TIVE", "Consulta documental"),
    (
        "RF58",
        "cuentas",
        "consultar usuarios admin",
        "Listado admin; mutaciones RF59 en CuentaAdminService (tag RF59, no RF58)",
    ),
    ("RF64", "soporte", "consultar incidencias", "Consulta bandeja"),
]

RF50_PENDING = (
    "RF50",
    "inicio",
    "agregar resumen inicio",
    "NO",
    "—",
    "—",
    "android/inicio (sin servicio agregación BE)",
    "N/A",
    "SI",
    "cliente",
    "Resumen vía múltiples APIs Android",
    "N/A",
    "SI",
    "HomeScreen.kt; sin *ResumenInicio* en backend/src/main/java",
    "PENDIENTE_IMPLEMENTACION",
)


def find_enclosing_method(content: str, pos: int) -> str:
    before = content[:pos]
    matches = list(METHOD_RE.finditer(before))
    return matches[-1].group(1) if matches else "?"


def rel_path(p: Path) -> str:
    try:
        return p.relative_to(JAVA_ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def scan_calls() -> list[dict]:
    grouped: dict[tuple, dict] = {}
    for path in sorted(JAVA_ROOT.rglob("*.java")):
        text = path.read_text(encoding="utf-8")
        if "OperacionCriticaLogger." not in text:
            continue
        clase = path.stem
        archivo = rel_path(path)
        for m in CALL_RE.finditer(text):
            sev = m.group(1).upper()
            modulo = m.group(2)
            rf = m.group(3)
            operacion = m.group(4)
            metodo = find_enclosing_method(text, m.start())
            key = (rf, modulo, operacion, clase, metodo)
            if key not in grouped:
                grouped[key] = {
                    "RF": rf,
                    "Componente": modulo,
                    "OperacionInterna": operacion,
                    "OperacionCritica": "SI",
                    "Clase": clase,
                    "Metodo": metodo,
                    "Archivo": archivo,
                    "Severidad": {sev},
                    "Timestamp": "SI",
                    "Origen": "backend.monitoreo.operacion",
                    "Mensaje": "MDC+LogSanitizer",
                    "Identificador": "IdentificadorMonitoreo",
                    "ProteccionDatos": "SI",
                    "Evidencia": f"{clase}.java",
                    "Estado": "CUBIERTO",
                }
            else:
                grouped[key]["Severidad"].add(sev)
    rows = []
    for g in grouped.values():
        sevs = "/".join(sorted(g["Severidad"]))
        g["Severidad"] = sevs
        rows.append(g)
    rows.sort(key=lambda r: (r["RF"], r["Componente"], r["OperacionInterna"], r["Clase"], r["Metodo"]))
    return rows


def scan_filter_row() -> dict:
    filt = JAVA_ROOT / "backend" / "monitoreo" / "CorrelationIdFilter.java"
    if not filt.is_file():
        return {}
    return {
        "RF": "OPS",
        "Componente": "monitoreo",
        "OperacionInterna": "correlation id HTTP",
        "OperacionCritica": "SI",
        "Clase": "CorrelationIdFilter",
        "Metodo": "doFilter",
        "Archivo": rel_path(filt),
        "Severidad": "N/A",
        "Timestamp": "SI",
        "Origen": "servlet filter",
        "Mensaje": "X-Correlation-Id en MDC",
        "Identificador": "correlationId",
        "ProteccionDatos": "SI",
        "Evidencia": "CorrelationIdFilter.java",
        "Estado": "CUBIERTO",
    }


def solo_lectura_rows() -> list[dict]:
    rows = []
    for rf, comp, op, nota in SOLO_LECTURA:
        rows.append(
            {
                "RF": rf,
                "Componente": comp,
                "OperacionInterna": op,
                "OperacionCritica": "NO",
                "Clase": "—",
                "Metodo": "—",
                "Archivo": "—",
                "Severidad": "N/A",
                "Timestamp": "SI",
                "Origen": "—",
                "Mensaje": nota,
                "Identificador": "—",
                "ProteccionDatos": "SI",
                "Evidencia": "Solo lectura / consulta",
                "Estado": "N/A_SOLO_LECTURA",
            }
        )
    return rows


def rf50_row() -> dict:
    keys = HEADER
    return dict(zip(keys, RF50_PENDING))


def main() -> None:
    cubiertos = scan_calls()
    extras = solo_lectura_rows()
    ops = scan_filter_row()
    all_rows = cubiertos + extras + [rf50_row()]
    if ops:
        all_rows.append(ops)

    def sort_key(r: dict) -> tuple:
        rf = r["RF"]
        order = 0 if rf == "OPS" else (1 if rf.startswith("RF") else 2)
        return (order, rf, r.get("OperacionInterna", ""), r.get("Clase", ""))

    all_rows.sort(key=sort_key)

    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=HEADER, quoting=csv.QUOTE_ALL)
        w.writeheader()
        w.writerows(all_rows)

    rfs_cub = sorted({r["RF"] for r in cubiertos if r["RF"].startswith("RF")})
    print(f"wrote {len(all_rows)} rows ({len(cubiertos)} CUBIERTO calls grouped, {len(extras)} N/A lectura)")
    print(f"RF instrumentados (>=1 op): {len(rfs_cub)} -> {', '.join(rfs_cub)}")


if __name__ == "__main__":
    main()