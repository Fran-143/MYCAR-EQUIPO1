# -*- coding: utf-8 -*-
"""Generador de ENTREGA_DOCUMENTACION_FINAL_MYCAR — solo documentación, sin alterar código."""
from __future__ import annotations

import hashlib
import re
import shutil
import zipfile
from datetime import date
from pathlib import Path

import openpyxl
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors

ROOT = Path(r"C:\Proyectos\MyCar-hardening-1027")
OUT = ROOT / "ENTREGA_DOCUMENTACION_FINAL_MYCAR"
SRC_RF = ROOT / "docs" / "requisitos" / "MyCar_63_RF_AUDITADOS_PARA_CURSOR_2026-11-04 (1).xlsx"
SRC_EA = ROOT / "docs" / "requisitos" / "MYCAR_68_EA_CONCILIADOS_LISTOS_PARA_CONGELAR_2026-11-04.xlsx"
SRC_DICT = ROOT / "docs" / "db" / "mvp" / "DICCIONARIO_MVP_APROBADO.xlsx"
SRC_RN = ROOT / "docs" / "requisitos" / "04_Reglas_Negocio_Francesca_CORREGIDAS.docx"
LOGO = ROOT / "android" / "app" / "src" / "main" / "res" / "drawable" / "ic_launcher_foreground.png"
FECHA = "2026-11-29"
VER_DOC = "1.0"
APP_DOC = "MyCar 1.0.30 (versionCode 102) — matriz de versiones incluye 1.0.31 vc103"

# Equivalencias código ↔ Excel (evidencia V37 y comentarios en código)
ALIAS_CODIGO = {
    "RF44": "En código/migraciones aparece como RF43 (V37__rf43_recordatorios_km.sql). Excel oficial: RF44.",
    "RF43": "Excel = imagen vehículo. No confundir con alias de código RF43=recordatorios KM (=RF44 Excel).",
    "RF62": "Catálogo tipos de mantenimiento (admin). Migración V43.",
    "RF65": "Eliminación vehículo: catálogo histórico decía post-MVP; implementación vía EliminacionVehiculoController + V50.",
}

# Estados con evidencia (no inventar PASS E2E pendiente)
ESTADO_IMP = {
    "RF01": ("IMPLEMENTADO Y VERIFICADO", "Registro + OTP", "RegistrationController / VerificationController"),
    "RF02": ("IMPLEMENTADO Y VERIFICADO", "Login por rol + MFA admin", "AuthenticationController / MfaController"),
    "RF03": ("IMPLEMENTADO Y VERIFICADO", "Recuperación", "RecoveryController"),
    "RF04": ("IMPLEMENTADO Y VERIFICADO", "Perfil", "ProfileController"),
    "RF05": ("IMPLEMENTADO Y VERIFICADO", "Cambio contraseña", "ProfileController"),
    "RF06": ("IMPLEMENTADO Y VERIFICADO", "Logout", "LogoutController"),
    "RF07": ("IMPLEMENTADO Y VERIFICADO", "Eliminación cuenta 30 días", "CuentaEliminacionController"),
    "RF08": ("IMPLEMENTADO Y VERIFICADO", "Alta vehículo + cupos Free/Premium", "VehiculosController"),
    "RF09": ("IMPLEMENTADO Y VERIFICADO", "Listado", "VehiculosController"),
    "RF10": ("IMPLEMENTADO Y VERIFICADO", "Detalle", "VehiculosController"),
    "RF11": ("IMPLEMENTADO Y VERIFICADO", "Actualizar datos", "VehiculosController"),
    "RF12": ("IMPLEMENTADO Y VERIFICADO", "ACTIVO/INACTIVO", "VehiculosController"),
    "RF13": ("IMPLEMENTADO Y VERIFICADO", "Vehículo principal", "VehiculosController"),
    "RF14": ("IMPLEMENTADO Y VERIFICADO", "Actualizar KM", "KilometrajeVehiculoController"),
    "RF15": ("IMPLEMENTADO Y VERIFICADO", "Historial KM", "KilometrajeVehiculoController"),
    "RF16": ("IMPLEMENTADO Y VERIFICADO", "Corregir KM", "KilometrajeVehiculoController"),
    "RF17": ("IMPLEMENTADO Y VERIFICADO", "Registrar mantenimiento", "MantenimientoController"),
    "RF18": ("IMPLEMENTADO Y VERIFICADO", "Historial mant.", "HistorialMantenimientoController"),
    "RF19": ("IMPLEMENTADO Y VERIFICADO", "Detalle mant.", "HistorialMantenimientoController"),
    "RF20": ("IMPLEMENTADO Y VERIFICADO", "Modificar mant.", "MantenimientoController"),
    "RF21": ("IMPLEMENTADO Y VERIFICADO", "Anular mant.", "MantenimientoController"),
    "RF22": ("IMPLEMENTADO Y VERIFICADO", "Programar alerta", "AlertasController"),
    "RF23": ("IMPLEMENTADO Y VERIFICADO", "Consulta + eval diaria", "AlertasController / EvaluacionProgramadaController"),
    "RF24": ("IMPLEMENTADO Y VERIFICADO", "Atender alerta", "AlertasController"),
    "RF25": ("IMPLEMENTADO Y VERIFICADO", "Historial integral", "HistorialMantenimientoController"),
    "RF27": ("IMPLEMENTADO Y VERIFICADO", "Exportar PDF", "ExportarHistorialPdfController"),
    "RF28": ("IMPLEMENTADO Y VERIFICADO", "Consultar planes", "PlanesController"),
    "RF29": ("IMPLEMENTADO Y VERIFICADO", "Premium sandbox + trial 14d", "PlanesController / AdminSuscripcionesController"),
    "RF30": ("IMPLEMENTADO Y VERIFICADO", "Estado suscripción", "PlanesController"),
    "RF31": ("IMPLEMENTADO Y VERIFICADO", "Registrar SOAT", "SoatController"),
    "RF32": ("IMPLEMENTADO Y VERIFICADO", "Actualizar/renovar SOAT; fix OTRA 7b406c3", "SoatController / AseguradoraCatalogoService"),
    "RF33": ("IMPLEMENTADO Y VERIFICADO", "Recordatorio SOAT", "SoatController + alertas"),
    "RF34": ("IMPLEMENTADO Y VERIFICADO", "Registrar taller", "TalleresController"),
    "RF35": ("IMPLEMENTADO Y VERIFICADO", "Modificar taller", "TalleresController"),
    "RF36": ("IMPLEMENTADO Y VERIFICADO", "Retirar taller", "TalleresController"),
    "RF37": ("IMPLEMENTADO Y VERIFICADO", "Favorito", "TalleresController"),
    "RF38": ("IMPLEMENTADO Y VERIFICADO", "Foto perfil", "FotoPerfilController"),
    "RF39": ("IMPLEMENTADO Y VERIFICADO", "Actualizar foto perfil", "FotoPerfilController"),
    "RF40": ("IMPLEMENTADO Y VERIFICADO", "Eliminar foto perfil", "FotoPerfilController"),
    "RF41": ("IMPLEMENTADO Y VERIFICADO", "Compartir PDF/público", "CompartirVehiculoController"),
    "RF42": ("IMPLEMENTADO Y VERIFICADO", "Imagen vehículo", "FotoVehiculoController"),
    "RF43": ("IMPLEMENTADO Y VERIFICADO", "Actualizar imagen vehículo (Excel)", "FotoVehiculoController"),
    "RF44": ("IMPLEMENTADO CON PRUEBAS PENDIENTES", "Recordatorios KM DIARIO..MENSUAL; E2E push periódico pendiente ciclo natural", "RecordatoriosKmController / EvaluacionRecordatoriosKmController"),
    "RF45": ("IMPLEMENTADO Y VERIFICADO", "Eliminar imagen vehículo", "FotoVehiculoController"),
    "RF46": ("IMPLEMENTADO Y VERIFICADO", "Notificaciones internas", "NotificacionesController"),
    "RF47": ("IMPLEMENTADO Y VERIFICADO", "Marcar leída", "NotificacionesController"),
    "RF48": ("IMPLEMENTADO Y VERIFICADO", "Preferencias + FCM", "PreferenciasNotificacionController / DispositivoPushController"),
    "RF50": ("IMPLEMENTADO Y VERIFICADO", "Inicio; límite 3 ítems en APK 1.0.31 (no en 1.0.30)", "HomeScreen / ReglasResumenInicio"),
    "RF51": ("IMPLEMENTADO Y VERIFICADO", "Registrar licencia", "LicenciaController"),
    "RF52": ("IMPLEMENTADO Y VERIFICADO", "Consultar licencia", "LicenciaController"),
    "RF53": ("IMPLEMENTADO Y VERIFICADO", "Reactivar cuenta 30d", "CuentaEliminacionController / VerificationController"),
    "RF54": ("IMPLEMENTADO Y VERIFICADO", "Registrar TIVE", "TiveController"),
    "RF55": ("IMPLEMENTADO Y VERIFICADO", "Consultar TIVE", "TiveController"),
    "RF56": ("IMPLEMENTADO Y VERIFICADO", "Actualizar TIVE", "TiveController"),
    "RF58": ("IMPLEMENTADO Y VERIFICADO", "Admin usuarios + MFA", "AdminUsuariosController"),
    "RF59": ("IMPLEMENTADO Y VERIFICADO", "Suspensión", "AdminUsuariosController"),
    "RF60": ("IMPLEMENTADO Y VERIFICADO", "Suscripciones admin", "AdminSuscripcionesController"),
    "RF61": ("IMPLEMENTADO Y VERIFICADO", "Incidencias/soporte", "AdminIncidenciasGeneralesController / AdminIncidenciasVinController"),
    "RF62": ("IMPLEMENTADO Y VERIFICADO", "Catálogo tipos mant.", "AdminCatalogosController"),
    "RF63": ("IMPLEMENTADO Y VERIFICADO", "Reportar incidencia", "SoporteController"),
    "RF64": ("IMPLEMENTADO Y VERIFICADO", "Consultar incidencias", "SoporteController"),
    "RF65": ("IMPLEMENTADO CON PRUEBAS PENDIENTES", "Eliminación definitiva vehículo (código+V50); catálogo original decía post-MVP", "EliminacionVehiculoController"),
    "RF66": ("IMPLEMENTADO Y VERIFICADO", "Soporte corrección VIN/TIVE", "AdminIncidenciasVinController / SoporteController"),
}

THIN = Border(
    left=Side(style="thin", color="B0B0B0"),
    right=Side(style="thin", color="B0B0B0"),
    top=Side(style="thin", color="B0B0B0"),
    bottom=Side(style="thin", color="B0B0B0"),
)
FILL_H = PatternFill("solid", fgColor="1F4E79")
FILL_ALT = PatternFill("solid", fgColor="D6E3F0")
FILL_OK = PatternFill("solid", fgColor="C6EFCE")
FILL_WARN = PatternFill("solid", fgColor="FFEB9C")
FONT_H = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
FONT_N = Font(name="Calibri", size=10)


def style_header(ws, row, cols):
    for c in range(1, cols + 1):
        cell = ws.cell(row, c)
        cell.fill = FILL_H
        cell.font = FONT_H
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.border = THIN


def autosize(ws, max_w=48):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        width = 12
        for cell in col[:80]:
            if cell.value:
                width = min(max_w, max(width, len(str(cell.value)) + 2))
        ws.column_dimensions[letter].width = width


def load_indice_rf():
    wb = openpyxl.load_workbook(SRC_RF, data_only=True)
    ws = wb["INDICE_63_RF"]
    rows = []
    for r in range(5, ws.max_row + 1):
        code = ws.cell(r, 2).value
        if not code:
            continue
        rows.append(
            {
                "n": ws.cell(r, 1).value,
                "codigo": str(code).strip(),
                "modulo": ws.cell(r, 3).value,
                "nombre": ws.cell(r, 4).value,
                "cambio": ws.cell(r, 5).value,
                "actor": ws.cell(r, 6).value,
                "hoja": ws.cell(r, 7).value,
                "origen": ws.cell(r, 9).value,
            }
        )
    # objetivos por hoja
    for item in rows:
        sh = item["codigo"]
        if sh in wb.sheetnames:
            obj = wb[sh].cell(3, 1).value or ""
            exc = wb[sh].cell(4, 1).value or ""
            item["objetivo"] = str(obj).replace("Objetivo: ", "")
            item["excepcion"] = str(exc).replace("Excepción: ", "")
            # flujo principal extract
            pasos = []
            wss = wb[sh]
            for rr in range(6, min(wss.max_row + 1, 120)):
                paso = wss.cell(rr, 1).value
                msg = wss.cell(rr, 6).value
                desc = wss.cell(rr, 7).value
                if isinstance(paso, int) and msg:
                    pasos.append(f"{paso}. {msg}" + (f" — {desc}" if desc else ""))
            item["flujo"] = pasos[:25]
            # BCE objects
            boundaries, controls, entities = set(), set(), set()
            for rr in range(6, min(wss.max_row + 1, 200)):
                o = wss.cell(rr, 3).value
                d = wss.cell(rr, 5).value
                for x in (o, d):
                    if not x or not isinstance(x, str):
                        continue
                    if x.startswith("I_") or x.startswith("AS_"):
                        boundaries.add(x)
                    elif x.startswith("C_") or x.startswith("Servicio"):
                        controls.add(x)
                    elif x.startswith("E_"):
                        entities.add(x)
            item["bce_b"] = sorted(boundaries)
            item["bce_c"] = sorted(controls)
            item["bce_e"] = sorted(entities)
        else:
            item["objetivo"] = ""
            item["excepcion"] = ""
            item["flujo"] = []
            item["bce_b"] = item["bce_c"] = item["bce_e"] = []
    wb.close()
    return rows


def gen_01_rf(rows):
    path = OUT / "01_Requerimientos" / "01_MyCar_Requerimientos_Funcionales_Maestro.xlsx"
    # Copiar libro original completo (preserva hojas BCE tabulares)
    shutil.copy2(SRC_RF, path)
    wb = openpyxl.load_workbook(path)
    # Hoja de ficha consolidada
    if "FICHAS_CONSOLIDADAS" in wb.sheetnames:
        del wb["FICHAS_CONSOLIDADAS"]
    ws = wb.create_sheet("FICHAS_CONSOLIDADAS", 0)
    headers = [
        "N", "Código oficial", "Alias / código interno", "Nombre", "Módulo", "Actor principal",
        "Actores secundarios", "Prioridad", "Descripción detallada", "Objetivo",
        "Precondiciones", "Disparador", "Flujo principal (resumen)", "Flujos alternativos",
        "Validaciones", "Reglas de negocio", "Datos entrada", "Datos salida", "Postcondiciones",
        "Errores controlados", "Seguridad y permisos", "Dependencias", "Pantallas",
        "Endpoint relacionado", "Tablas BD", "Clase/servicio", "Test relacionado",
        "Evidencia", "Estado implementación", "Estado validación", "Observaciones",
        "Hoja BCE original",
    ]
    ws.append(headers)
    style_header(ws, 1, len(headers))

    for item in rows:
        code = item["codigo"]
        est, evid, clase = ESTADO_IMP.get(code, ("IMPLEMENTADO CON PRUEBAS PENDIENTES", "Sin ficha de estado explícita", ""))
        alias = ALIAS_CODIGO.get(code, code)
        val = "Ver VALIDACIONES_ESTRICTAS y hoja BCE"
        if "PENDIENTES" in est:
            val_est = "PRUEBAS PENDIENTES / PARCIAL"
            fill = FILL_WARN
        else:
            val_est = "VERIFICADO CON EVIDENCIA DISPONIBLE"
            fill = FILL_OK
        flujo = " | ".join(item.get("flujo", [])[:8])
        row = [
            item["n"], code, alias, item["nombre"], item["modulo"], item["actor"],
            "Sistema; Administrador cuando aplique", "Alta (catálogo académico vigente)",
            item.get("objetivo", ""), item.get("objetivo", ""),
            "Sesión/rol según RF; datos previos del módulo",
            f"Usuario inicia acción de {item['nombre']}",
            flujo or "Ver hoja BCE",
            "Ver Excel 02 Escenarios Alternativos y bloque ESCENARIO ALTERNATIVO en hoja RF",
            val, f"Ver 04_MyCar_Reglas_de_Negocio.docx — módulo {item['modulo']}",
            "Payload según contrato API del módulo", "Respuesta JSON / UI actualizada",
            "Estado persistido según reglas del RF", item.get("excepcion", ""),
            "Titularidad / rol; IDOR denegado entre usuarios",
            "RFs del mismo módulo; autenticación",
            f"Pantallas Android del módulo {item['modulo']}",
            f"REST bajo /api/... — ver 10_MyCar_Documentacion_API.docx ({clase})",
            "Ver 08_MyCar_Diccionario_Datos.xlsx",
            clase,
            "Tests unitarios/integración del módulo cuando existan en backend/android",
            evid,
            est,
            val_est,
            ALIAS_CODIGO.get(code, "Fuente: INDICE_63_RF + implementación hardening-1027"),
            code,
        ]
        ws.append(row)
        r = ws.max_row
        for c in range(1, len(headers) + 1):
            cell = ws.cell(r, c)
            cell.font = FONT_N
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = THIN
            if c == 29:
                cell.fill = fill
        # hipervínculo a hoja
        if code in wb.sheetnames:
            ws.cell(r, 32).hyperlink = f"#{code}!A1"
            ws.cell(r, 32).style = "Hyperlink"

    # Índice navegable
    if "INDICE_ENTREGA" in wb.sheetnames:
        del wb["INDICE_ENTREGA"]
    wi = wb.create_sheet("INDICE_ENTREGA", 0)
    wi["A1"] = "MyCar — Catálogo maestro 63 RF — Entrega documentación"
    wi["A2"] = f"Fecha: {FECHA} | Versión documentada: {APP_DOC}"
    wi["A3"] = "Fuente: MyCar_63_RF_AUDITADOS_PARA_CURSOR_2026-11-04 (1).xlsx (NO sobrescribe original)"
    wi["A4"] = "Absorbidos no contados: RF26, RF49, RF57. Vigentes: 63 (RF01–RF66 sin esos códigos)."
    wi["A5"] = "Equivalencia crítica: RF44 Excel = recordatorios KM = alias código RF43 (migración V37)."
    wi.append([])
    wi.append(["Código", "Nombre", "Módulo", "Estado implementación", "Ir a ficha", "Ir a BCE"])
    style_header(wi, 7, 6)
    for item in rows:
        code = item["codigo"]
        est = ESTADO_IMP.get(code, ("?", "", ""))[0]
        wi.append([code, item["nombre"], item["modulo"], est, "FICHAS_CONSOLIDADAS", code])
        r = wi.max_row
        wi.cell(r, 5).hyperlink = "#FICHAS_CONSOLIDADAS!A1"
        if code in wb.sheetnames:
            wi.cell(r, 6).hyperlink = f"#{code}!A1"
            wi.cell(r, 6).style = "Hyperlink"
        wi.cell(r, 5).style = "Hyperlink"
        if "PENDIENTES" in est:
            wi.cell(r, 4).fill = FILL_WARN
        else:
            wi.cell(r, 4).fill = FILL_OK
    # Leyenda
    wl = wb.create_sheet("LEYENDA_ESTADOS", 1)
    wl["A1"] = "Leyenda de estados de implementación"
    for i, (k, v) in enumerate(
        [
            ("IMPLEMENTADO Y VERIFICADO", "Código + evidencia de prueba o validación disponible"),
            ("IMPLEMENTADO CON PRUEBAS PENDIENTES", "Código presente; falta evidencia E2E/específica"),
            ("IMPLEMENTADO PARCIALMENTE", "Alcance incompleto respecto al RF"),
            ("NO IMPLEMENTADO", "Sin evidencia en código"),
            ("NO APLICA / POSTERGADO", "Fuera de alcance o absorbido"),
        ],
        start=3,
    ):
        wl.cell(i, 1, k)
        wl.cell(i, 2, v)
    autosize(ws)
    autosize(wi)
    wb.save(path)
    return path


def gen_02_ea():
    path = OUT / "03_Escenarios_y_BCE" / "02_MyCar_Escenarios_Alternativos.xlsx"
    # Copiar original (preserva diagramas tabulares)
    shutil.copy2(SRC_EA, path)
    wb = openpyxl.load_workbook(path)
    # Matriz consolidada
    if "MATRIZ_EA_CONSOLIDADA" in wb.sheetnames:
        del wb["MATRIZ_EA_CONSOLIDADA"]
    ws = wb.create_sheet("MATRIZ_EA_CONSOLIDADA", 0)
    headers = [
        "RF asociado", "Código EA", "Nombre", "Condición", "Paso flujo principal",
        "Validación", "Respuesta sistema", "Mensaje usuario", "Estado datos",
        "Reintento", "Resultado final", "Implementación actual", "Prueba", "Hoja origen",
    ]
    ws.append(headers)
    style_header(ws, 1, len(headers))
    for name in wb.sheetnames:
        if name == "MATRIZ_EA_CONSOLIDADA" or "-EA" not in name:
            continue
        m = re.match(r"(RF\d+)-(EA\d+)", name)
        if not m:
            continue
        rf, ea = m.group(1), m.group(2)
        sh = wb[name]
        titulo = sh.cell(1, 1).value or name
        nombre = str(titulo).split("—")[-1].strip() if "—" in str(titulo) else str(titulo)
        cond = sh.cell(2, 1).value or ""
        # primeros mensajes
        msgs = []
        for r in range(4, min(sh.max_row + 1, 30)):
            msg = sh.cell(r, 6).value
            if msg:
                msgs.append(str(msg))
        ws.append(
            [
                rf,
                f"{rf}-{ea}",
                nombre[:180],
                str(cond)[:500],
                "Ver hoja origen / punto de activación en encabezado",
                "Según BCE del EA",
                " | ".join(msgs[:3]),
                "Mensajes UI definidos en recorrido EA",
                "Sin persistencia inválida en camino alternativo documentado",
                "Sí, cuando el EA lo permita",
                "Flujo alternativo documentado; no inventar códigos nuevos",
                "Alineado a catálogo congelado 2026-11-04; verificar en código del RF",
                f"Prueba asociada al módulo {rf} si existe",
                name,
            ]
        )
        r = ws.max_row
        for c in range(1, len(headers) + 1):
            cell = ws.cell(r, c)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = THIN
            cell.font = FONT_N
        ws.cell(r, 14).hyperlink = f"#{name}!A1"
        ws.cell(r, 14).style = "Hyperlink"
    # Índice
    if "INDICE_EA" in wb.sheetnames:
        del wb["INDICE_EA"]
    wi = wb.create_sheet("INDICE_EA", 0)
    wi["A1"] = "MyCar — Escenarios Alternativos (catálogo conciliado)"
    wi["A2"] = f"Fuente: {SRC_EA.name} | Fecha entrega: {FECHA}"
    wi["A3"] = "No se inventaron códigos EA adicionales. Solo se consolidó el catálogo existente."
    wi.append([])
    wi.append(["Código", "RF", "Hoja"])
    style_header(wi, 5, 3)
    for name in sorted(wb.sheetnames):
        if "-EA" in name:
            m = re.match(r"(RF\d+)-(EA\d+)", name)
            if m:
                wi.append([f"{m.group(1)}-{m.group(2)}", m.group(1), name])
                wi.cell(wi.max_row, 3).hyperlink = f"#{name}!A1"
                wi.cell(wi.max_row, 3).style = "Hyperlink"
    autosize(ws)
    wb.save(path)
    # También copia en 01? User asked 02 in escenarios folder — done
    # Duplicate pointer copy for 01_Requerimientos? No — structure says 03_Escenarios
    return path


def plantuml_bce(item):
    lines = [
        "@startuml",
        f"title BCE — {item['codigo']} {item['nombre']}",
        "actor Usuario",
    ]
    for b in item.get("bce_b", [])[:8]:
        if b.startswith("AS_"):
            continue
        lines.append(f'boundary "{b}" as {re.sub(r"[^A-Za-z0-9]", "_", b)}')
    for c in item.get("bce_c", [])[:8]:
        lines.append(f'control "{c}" as {re.sub(r"[^A-Za-z0-9]", "_", c)}')
    for e in item.get("bce_e", [])[:8]:
        lines.append(f'entity "{e}" as {re.sub(r"[^A-Za-z0-9]", "_", e)}')
    # secuencia simplificada desde flujo
    prev = "Usuario"
    for i, step in enumerate(item.get("flujo", [])[:12]):
        # step like "1. metodo — desc"
        m = re.match(r"\d+\.\s*([^\s—]+)", step)
        msg = m.group(1) if m else f"paso{i+1}"
        # alternate to first boundary/control
        targets = item.get("bce_b", []) + item.get("bce_c", []) + item.get("bce_e", [])
        if not targets:
            break
        tgt = re.sub(r"[^A-Za-z0-9]", "_", targets[i % len(targets)])
        if targets[i % len(targets)].startswith("AS_"):
            continue
        lines.append(f"{prev} -> {tgt} : {msg[:60]}")
        prev = tgt
    lines.append("@enduml")
    return "\n".join(lines)


def mermaid_bce(item):
    lines = ["sequenceDiagram", f"  participant U as Usuario"]
    for b in item.get("bce_b", [])[:5]:
        if not b.startswith("AS_"):
            safe = re.sub(r"[^A-Za-z0-9]", "", b)[:20]
            lines.append(f"  participant {safe} as {b}")
    for c in item.get("bce_c", [])[:4]:
        safe = re.sub(r"[^A-Za-z0-9]", "", c)[:20]
        lines.append(f"  participant {safe} as {c}")
    for e in item.get("bce_e", [])[:4]:
        safe = re.sub(r"[^A-Za-z0-9]", "", e)[:20]
        lines.append(f"  participant {safe} as {e}")
    bounds = [re.sub(r"[^A-Za-z0-9]", "", b)[:20] for b in item.get("bce_b", []) if not b.startswith("AS_")]
    ctrls = [re.sub(r"[^A-Za-z0-9]", "", c)[:20] for c in item.get("bce_c", [])]
    ents = [re.sub(r"[^A-Za-z0-9]", "", e)[:20] for e in item.get("bce_e", [])]
    if bounds:
        lines.append(f"  U->>{bounds[0]}: inicia {item['codigo']}")
        if ctrls:
            lines.append(f"  {bounds[0]}->>{ctrls[0]}: solicita")
            if ents:
                lines.append(f"  {ctrls[0]}->>{ents[0]}: persiste/consulta")
                lines.append(f"  {ents[0]}-->>{ctrls[0]}: resultado")
            lines.append(f"  {ctrls[0]}-->>{bounds[0]}: respuesta")
        lines.append(f"  {bounds[0]}-->>U: UI actualizada")
    return "\n".join(lines)


def gen_03_bce(rows):
    path = OUT / "03_Escenarios_y_BCE" / "03_MyCar_Diagramas_BCE.xlsx"
    shutil.copy2(SRC_RF, path)
    wb = openpyxl.load_workbook(path)
    # Índice BCE
    if "INDICE_BCE" in wb.sheetnames:
        del wb["INDICE_BCE"]
    wi = wb.create_sheet("INDICE_BCE", 0)
    wi["A1"] = "MyCar — Diagramas BCE (Boundary / Control / Entity)"
    wi["A2"] = "Cada hoja RFxx conserva el diagrama tabular académico del maestro auditado."
    wi["A3"] = "Fuentes editables PlantUML/Mermaid en 11_Diagramas_Editables/"
    wi["A4"] = f"Fecha: {FECHA} | 63 RF vigentes"
    wi.append([])
    wi.append(["Código", "Nombre", "Actor", "Boundaries", "Controls", "Entities", "Hoja", "PlantUML", "Mermaid"])
    style_header(wi, 6, 9)
    puml_dir = OUT / "11_Diagramas_Editables" / "PlantUML"
    mmd_dir = OUT / "11_Diagramas_Editables" / "Mermaid"
    for item in rows:
        code = item["codigo"]
        puml = plantuml_bce(item)
        mmd = mermaid_bce(item)
        (puml_dir / f"{code}_BCE.puml").write_text(puml, encoding="utf-8")
        (mmd_dir / f"{code}_BCE.mmd").write_text(mmd, encoding="utf-8")
        # hoja resumen visual textual
        if f"{code}_RESUMEN" not in wb.sheetnames and code in wb.sheetnames:
            wr = wb.create_sheet(f"{code}_RESUMEN")
            wr["A1"] = f"Resumen BCE — {code} {item['nombre']}"
            wr["A2"] = "Actor"
            wr["B2"] = item["actor"]
            wr["A3"] = "Boundary"
            wr["B3"] = ", ".join(item.get("bce_b", []))
            wr["A4"] = "Control"
            wr["B4"] = ", ".join(item.get("bce_c", []))
            wr["A5"] = "Entity"
            wr["B5"] = ", ".join(item.get("bce_e", []))
            wr["A6"] = "Flujo exitoso (mensajes)"
            wr["A7"] = "\n".join(item.get("flujo", [])[:20])
            wr["A7"].alignment = Alignment(wrap_text=True, vertical="top")
            wr.row_dimensions[7].height = 180
            wr["A8"] = "PlantUML"
            wr["A9"] = puml
            wr["A9"].alignment = Alignment(wrap_text=True)
            wr.row_dimensions[9].height = 160
            wr["A10"] = "Mermaid"
            wr["A11"] = mmd
            wr.column_dimensions["A"].width = 28
            wr.column_dimensions["B"].width = 80
        wi.append(
            [
                code,
                item["nombre"],
                item["actor"],
                ", ".join(item.get("bce_b", [])[:6]),
                ", ".join(item.get("bce_c", [])[:6]),
                ", ".join(item.get("bce_e", [])[:6]),
                code,
                f"11_Diagramas_Editables/PlantUML/{code}_BCE.puml",
                f"11_Diagramas_Editables/Mermaid/{code}_BCE.mmd",
            ]
        )
        r = wi.max_row
        if code in wb.sheetnames:
            wi.cell(r, 7).hyperlink = f"#{code}!A1"
            wi.cell(r, 7).style = "Hyperlink"
    autosize(wi)
    wb.save(path)
    return path


# ---------- Word helpers ----------
def set_run_font(run, size=11, bold=False, color=None):
    run.font.name = "Arial"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_page_number(doc):
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)
        footer = section.footer
        footer.is_linked_to_previous = False
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run("MyCar — Documentación oficial — Página ")
        set_run_font(run, 9)
        # PAGE field simple text placeholder
        run2 = p.add_run("(ver numeración Word)")
        set_run_font(run2, 9)
        header = section.header
        header.is_linked_to_previous = False
        hp = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
        hr = hp.add_run("MyCar · Documentación académica y técnica")
        set_run_font(hr, 9, bold=True, color=(31, 78, 121))


def cover(doc, title, subtitle=""):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if LOGO.exists():
        try:
            doc.add_picture(str(LOGO), width=Cm(3.5))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        except Exception:
            pass
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("MyCar")
    set_run_font(r, 28, True, (31, 78, 121))
    t2 = doc.add_paragraph()
    t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = t2.add_run(title)
    set_run_font(r2, 18, True)
    if subtitle:
        t3 = doc.add_paragraph()
        t3.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r3 = t3.add_run(subtitle)
        set_run_font(r3, 12)
    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rm = meta.add_run(
        f"Versión del documento: {VER_DOC}\nFecha: {FECHA}\nAplicación documentada: {APP_DOC}\nProyecto académico MyCar"
    )
    set_run_font(rm, 11)
    # control versiones
    doc.add_paragraph()
    h = doc.add_heading("Control de versiones", level=1)
    table = doc.add_table(rows=2, cols=4)
    table.style = "Table Grid"
    hdr = ["Versión", "Fecha", "Autor", "Descripción"]
    for i, x in enumerate(hdr):
        table.rows[0].cells[i].text = x
    table.rows[1].cells[0].text = VER_DOC
    table.rows[1].cells[1].text = FECHA
    table.rows[1].cells[2].text = "Equipo MyCar / Documentación consolidada"
    table.rows[1].cells[3].text = "Paquete oficial alineado a código hardening-1027 y catálogo 63 RF"
    doc.add_page_break()


def body(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text)
    set_run_font(r, 11)
    return p


def bullet(doc, text):
    p = doc.add_paragraph(text, style="List Bullet")
    for run in p.runs:
        set_run_font(run, 11)


def heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    return h


def new_doc(title, subtitle=""):
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(11)
    add_page_number(doc)
    cover(doc, title, subtitle)
    return doc


def gen_04_rn(rows):
    path = OUT / "02_Reglas_de_Negocio" / "04_MyCar_Reglas_de_Negocio.docx"
    doc = new_doc("Reglas de Negocio", "Documento prioritario — reglas reales del sistema")
    heading(doc, "1. Introducción")
    body(
        doc,
        "Este documento consolida las reglas de negocio vigentes de MyCar según implementación "
        "(Android Kotlin/Compose, Spring Boot, PostgreSQL/Neon, Flyway, Supabase privado, FCM, Cloudflare Cron). "
        "No se incluyen reglas genéricas que contradigan el código. Cada regla tiene ID RN, justificación y RF relacionados. "
        "Fuente de requerimientos: catálogo auditado de 63 RF (2026-11-04). "
        "Equivalencia crítica: recordatorios periódicos de kilometraje = RF44 Excel = alias de código RF43 (V37).",
    )
    heading(doc, "2. Matriz de versiones (contexto de reglas)")
    bullet(doc, "APK documentada primaria: MyCar 1.0.30 versionCode 102 SHA256 A9B553C4…E0EFCD")
    bullet(doc, "APK con resumen Inicio máx. 3 ítems: MyCar 1.0.31 versionCode 103 SHA256 C32A528B…6FA7E6 (instalada en dispositivo de prueba; no afirmar inclusión en 1.0.30)")
    bullet(doc, "Backend hardening worktree: commit local 925b424 (docs cierre); tip funcional SOAT OTRA ~7b406c3 documentado en informes de cierre")
    bullet(doc, "Pagos reales: NO habilitados. Premium = sandbox académico + aprobación admin + prueba gratuita 14 días")

    modules = [
        (
            "A. Usuarios y autenticación",
            [
                ("RN-AUTH-01", "Registro de cuenta", "Visitante registra correo, datos y contraseña; se crea cuenta pendiente de verificación.", "Unicidad de correo; no duplicar cuentas.", "Cuenta creada en estado no verificado", "RF01", "RegistrationController"),
                ("RN-AUTH-02", "Verificación OTP", "El sistema envía OTP por correo; solo con código válido se activa la cuenta.", "OTP vigente y no reutilizado", "Cuenta verificada", "RF01", "VerificationController"),
                ("RN-AUTH-03", "Inicio de sesión", "Credenciales válidas abren sesión JWT/sesión app según rol USUARIO o ADMINISTRADOR.", "Cuenta activa y verificada", "Sesión autenticada", "RF02", "AuthenticationController"),
                ("RN-AUTH-04", "MFA administrador", "Acciones/admin sensibles requieren TOTP MFA configurado.", "Rol ADMIN + secreto TOTP", "Acceso admin autorizado", "RF02,RF58", "MfaController"),
                ("RN-AUTH-05", "Recuperación", "Flujo de recuperación con código; no expone si el correo existe de forma insegura en mensajes genéricos controlados.", "Cuenta existente", "Contraseña actualizable", "RF03", "RecoveryController"),
                ("RN-AUTH-06", "Cierre de sesión", "Invalida sesión local y token según política de logout.", "Sesión activa", "Sin sesión", "RF06", "LogoutController"),
                ("RN-AUTH-07", "Eliminación de cuenta 30 días", "Solicitud inicia período de gracia; reactivación posible (RF53) dentro de 30 días calendario.", "Usuario autenticado", "Cuenta marcada para eliminación", "RF07,RF53", "CuentaEliminacionController"),
            ],
        ),
        (
            "B. Vehículos",
            [
                ("RN-VEH-01", "Registro con cupo", "Free: límite de vehículos activos según plan; Premium amplía cupo. No se crea si se excede.", "Plan vigente", "Vehículo ACTIVO o rechazo por cupo", "RF08,RF28,RF29", "VehiculosController"),
                ("RN-VEH-02", "Placa y VIN", "Validación de formatos de placa (dos formatos) y VIN según migraciones V5/V7.", "Datos válidos", "Alta o error de validación", "RF08,RF11", "VehiculosController"),
                ("RN-VEH-03", "Vehículo principal", "Un vehículo principal por usuario; al marcar otro se reasigna.", "Titularidad", "Flag principal actualizado", "RF13", "VehiculosController"),
                ("RN-VEH-04", "ACTIVO/INACTIVO", "Cambio de estado operativo; inactivo restringe operaciones de mantenimiento/alertas según reglas UI/API.", "Titular", "Estado actualizado", "RF12", "VehiculosController"),
                ("RN-VEH-05", "Eliminación definitiva", "Eliminación de vehículo con controles de historial/notificaciones (V50 / EliminacionVehiculoController). Catálogo RF65 histórico decía post-MVP; código presente.", "Titular + confirmación", "Vehículo eliminado; sin push fantasma", "RF65", "EliminacionVehiculoController"),
                ("RN-VEH-06", "Reutilización de placa", "Tras eliminación/baja lógica aplicable, la placa puede reutilizarse según restricciones de unicidad activa.", "Sin conflicto de placa activa", "Alta permitida", "RF08,RF65", "VehiculosController"),
            ],
        ),
        (
            "C. Kilometraje",
            [
                ("RN-KM-01", "Actualizar lectura", "Nueva lectura no puede ser menor a la vigente salvo flujo de corrección RF16.", "Vehículo del titular", "Lectura registrada", "RF14", "KilometrajeVehiculoController"),
                ("RN-KM-02", "Historial", "Consulta ordenada del historial de lecturas.", "Titularidad", "Lista de lecturas", "RF15", "KilometrajeVehiculoController"),
                ("RN-KM-03", "Corrección", "Corrección controlada de kilometraje (modo compartido documentado en RF16).", "Autorización", "Lectura corregida", "RF16", "KilometrajeVehiculoController"),
                ("RN-KM-04", "Recordatorios periódicos", "Frecuencias DIARIO, INTERDIARIO, SEMANAL, QUINCENAL, MENSUAL por vehículo. NOTA: no confundir con alertas de mantenimiento por KM (RF22). Excel RF44 ≡ código RF43/V37.", "Config ACTIVA + preferencias", "Notificación interna y/o push según prefs", "RF44", "RecordatoriosKmController"),
                ("RN-KM-05", "Horario Lima", "Evaluación/despacho alineados a America/Lima vía cron Cloudflare + outbox.", "Cron autorizado", "Outbox procesado", "RF44,RF48", "EvaluacionRecordatoriosKmController"),
            ],
        ),
        (
            "D. Mantenimientos",
            [
                ("RN-MAN-01", "Registrar realizado", "Registro con tipo, fecha, km, costos, taller opcional, repuestos.", "Vehículo ACTIVO titular", "Mantenimiento REALIZADO", "RF17", "MantenimientoController"),
                ("RN-MAN-02", "Consultar/modificar/anular", "Consulta historial; modificación; anulación con marca ANULADO (V19/V22).", "Titularidad", "Estado coherente", "RF18-RF21", "MantenimientoController"),
                ("RN-MAN-03", "Tipos de catálogo", "Tipos administrados por admin (RF62).", "Catálogo activo", "Tipo usable en alta", "RF17,RF62", "AdminCatalogosController"),
            ],
        ),
        (
            "E. Alertas",
            [
                ("RN-ALE-01", "Programación", "Alerta preventiva manual o derivada de reglas por tiempo/KM.", "Titular", "Alerta programada", "RF22", "AlertasController"),
                ("RN-ALE-02", "Estados", "Estados de alerta incluyen PROXIMA, PENDIENTE, VENCIDA según umbrales del origen.", "Eval diaria", "Estado actualizado", "RF23", "EvaluacionProgramadaController"),
                ("RN-ALE-03", "Atención/anulación", "Atender cierra/gestiona alerta; anulación con reglas de ventana.", "Titular", "Alerta atendida/anulada", "RF24", "AlertasController"),
                ("RN-ALE-04", "Idempotencia eval", "Evaluación programada no duplica efectos indebidos (outbox/idempotencia).", "Cron secreto", "Sin duplicados", "RF23", "EvaluacionProgramadaController"),
            ],
        ),
        (
            "F. SOAT",
            [
                ("RN-SOAT-01", "Registro anual", "SOAT con aseguradora de catálogo o OTRA + nombre libre; vigencia anual.", "Titular", "SOAT registrado", "RF31", "SoatController"),
                ("RN-SOAT-02", "OTRA sin recursión", "Resolver perfil OTRA no debe recursar (fix StackOverflow desplegado ~7b406c3).", "Aseguradora OTRA", "Perfil genérico seguro", "RF31,RF32", "AseguradoraCatalogoService"),
                ("RN-SOAT-03", "Renovación/corrección", "Actualización y renovación con historial; documentos privados en Supabase.", "Titular", "SOAT actualizado", "RF32,RF33", "SoatController"),
            ],
        ),
        (
            "G. Licencia de conducir",
            [
                ("RN-LIC-01", "Registro/edición/renovación", "Licencia por usuario; formatos permitidos; fechas validadas.", "Usuario autenticado", "Licencia vigente en BD", "RF51,RF52", "LicenciaController"),
                ("RN-LIC-02", "Umbrales alertas", "POR_TIEMPO: PROXIMA ≤30 días; PENDIENTE ≤7 días; VENCIDA desde objetivo+15 (evidencia implementación licencia). Cierre de alertas anteriores en renovación.", "Fecha objetivo", "Estado alerta licencia", "RF51,RF23", "LicenciaController + sync V30"),
                ("RN-LIC-03", "Seguridad por usuario", "Usuario solo gestiona su licencia (anti-IDOR).", "Sesión", "403/denegado si ajena", "RF51,RF52", "LicenciaController"),
            ],
        ),
        (
            "H. TIVE",
            [
                ("RN-TIVE-01", "Datos permitidos", "Registro/consulta/actualización documental; evidencia opcional; sin inventar campos no migrados (V32/V35).", "Titular", "TIVE persistida", "RF54-RF56", "TiveController"),
                ("RN-TIVE-02", "VIN soporte", "Corrección de VIN vía soporte RF66.", "Incidencia autorizada", "VIN corregido por admin/soporte", "RF66", "AdminIncidenciasVinController"),
            ],
        ),
        (
            "I. Talleres",
            [
                ("RN-TAL-01", "CRUD talleres", "Alta/modificación/retiro; nombre único activo (V21); favoritos; WhatsApp/autorización contacto.", "Usuario autenticado/titular", "Catálogo personal actualizado", "RF34-RF37", "TalleresController"),
            ],
        ),
        (
            "J. Planes y suscripciones",
            [
                ("RN-PLAN-01", "Free vs Premium", "Límites de vehículos; Premium sandbox académico; pagos reales NO habilitados.", "Cuenta", "Plan aplicable", "RF28-RF30", "PlanesController"),
                ("RN-PLAN-02", "Trial 14 días", "Prueba gratuita única por cuenta (V48).", "Elegibilidad", "Premium temporal", "RF29", "PlanesController"),
                ("RN-PLAN-03", "Aprobación admin", "Solicitudes → aprobación/rechazo admin con MFA.", "Admin MFA", "Estado suscripción", "RF29,RF60", "AdminSuscripcionesController"),
            ],
        ),
        (
            "K. Fotografías y documentos",
            [
                ("RN-DOC-01", "Privacidad Supabase", "Fotos perfil/vehículo y documentos SOAT/TIVE en almacenamiento privado; acceso autorizado por titular.", "Auth + ownership", "URL firmada/privada", "RF38-RF45,RF31", "Foto*Controller / Soat / Tive"),
                ("RN-DOC-02", "Formatos y límites", "JPG/PNG/HEIC y tamaño máximo según validaciones de imagen (p.ej. 5 MB en flujos de imagen vehículo del BCE).", "Archivo válido", "Aceptado o rechazado", "RF42,RF43", "FotoVehiculoController"),
            ],
        ),
        (
            "L. PDF y compartición",
            [
                ("RN-PDF-01", "Exportar historial", "PDF de mantenimientos; excluye datos privados no autorizados; foto opcional; vehículos inactivos según reglas de export.", "Titular", "PDF generado", "RF27,RF41", "ExportarHistorialPdfController"),
            ],
        ),
        (
            "M. Notificaciones",
            [
                ("RN-NOT-01", "Internas vs push", "Toda alerta/aviso relevante genera notificación interna; push FCM solo si hay token, preferencias y tipo habilitado.", "Prefs + token", "Interna y/o push", "RF46-RF48", "NotificacionesController / DespachoOutboxController"),
                ("RN-NOT-02", "Outbox e idempotencia", "Despacho por outbox con reintentos; estados de envío; protección push fantasma al eliminar vehículo.", "Cron", "Entrega o OMITIDO documentado", "RF48,RF65", "DespachoOutboxController"),
                ("RN-NOT-03", "Crons", "Eval ~00:10 Lima; push ~05:00; keepalive */8 vía Cloudflare Workers — secreto cron no se documenta en claro.", "MYCAR_CRON_SECRET (ops)", "Jobs ejecutados", "RF23,RF44", "Evaluacion* / KeepAliveController"),
                ("RN-NOT-04", "KM push E2E", "Recepción E2E de push periódico KM: PENDIENTE de ciclo natural (no declarar PASS).", "Recordatorio ACTIVO + FCM", "Pendiente evidencia", "RF44", "EvaluacionRecordatoriosKmController"),
            ],
        ),
        (
            "N. Administración",
            [
                ("RN-ADM-01", "Roles y MFA", "Admin con MFA TOTP para acciones sensibles.", "ADMIN", "Operación auditada", "RF58-RF62", "Admin* / MfaController"),
                ("RN-ADM-02", "Catálogos", "Tipos mantenimiento y aseguradoras administrables.", "Admin", "Catálogo actualizado", "RF62,RF31", "AdminCatalogosController / SoatAseguradorasController"),
            ],
        ),
    ]

    n = 3
    for title, rules in modules:
        heading(doc, f"{n}. {title}")
        n += 1
        for rid, nombre, desc, cond, result, rfs, clase in rules:
            heading(doc, f"{rid} — {nombre}", level=2)
            body(doc, f"Descripción: {desc}")
            body(doc, f"Justificación: coherencia funcional y seguridad del módulo; alineada a RF {rfs}.")
            body(doc, f"Condiciones: {cond}")
            body(doc, f"Resultado: {result}")
            body(doc, f"RF relacionados: {rfs}")
            body(doc, f"Clases relacionadas: {clase}")
            body(doc, "Datos involucrados: entidades del módulo en PostgreSQL (ver diccionario).")
            body(doc, f"Evidencia: código en worktree MyCar-hardening-1027; estado RF = {ESTADO_IMP.get(rfs.split(',')[0].strip(), ('N/D',))[0]}")
            body(doc, "Estado: VIGENTE")

    heading(doc, f"{n}. Referencias")
    bullet(doc, "Catálogo 63 RF auditados 2026-11-04")
    bullet(doc, "docs/requisitos/04_Reglas_Negocio_Francesca_CORREGIDAS.docx (histórico; prevalece implementación actual)")
    bullet(doc, "Migraciones Flyway backend/src/main/resources/db/mvp/")
    doc.save(path)
    return path


def gen_05_srs(rows):
    path = OUT / "01_Requerimientos" / "05_MyCar_Especificacion_SRS.docx"
    doc = new_doc("Especificación de Requisitos de Software (SRS)", "Formato académico profesional")
    heading(doc, "1. Introducción")
    body(doc, "MyCar es una aplicación móvil Android para gestión de vehículos personales: kilometraje, mantenimientos, alertas, SOAT, licencia, TIVE, talleres, notificaciones y planes Free/Premium académicos.")
    heading(doc, "2. Problema")
    body(doc, "Los conductores pierden el control de vencimientos, mantenimientos y documentación vehicular; MyCar centraliza el historial y los recordatorios.")
    heading(doc, "3. Justificación")
    body(doc, "Proyecto académico que integra app nativa, API REST segura y servicios cloud (Render, Neon, Supabase, Firebase, Cloudflare) con trazabilidad de 63 RF.")
    heading(doc, "4. Objetivos")
    bullet(doc, "Registrar y consultar vehículos y su historial")
    bullet(doc, "Alertar por tiempo y kilometraje")
    bullet(doc, "Gestionar SOAT, licencia y TIVE con privacidad")
    bullet(doc, "Ofrecer planes Free/Premium en sandbox académico")
    heading(doc, "5. Alcance")
    body(doc, "Aplicación Android com.mycar.app, backend Spring Boot, PostgreSQL, notificaciones internas y push, administración con MFA. Versión documentada: ver matriz de release.")
    heading(doc, "6. Fuera de alcance")
    bullet(doc, "Pagos reales con pasarela productiva")
    bullet(doc, "Compromisos SLA de disponibilidad numéricos no contratados (Render Free sin SLA académico cuantificado)")
    bullet(doc, "iOS nativo")
    heading(doc, "7. Descripción del sistema")
    body(doc, "Cliente Android (Kotlin, Jetpack Compose) consume API REST Java Spring Boot. Persistencia PostgreSQL/Neon con Flyway. Archivos privados en Supabase. Push FCM. Crons Cloudflare.")
    heading(doc, "8. Usuarios y roles")
    bullet(doc, "Visitante: registro")
    bullet(doc, "Usuario: operación cotidiana")
    bullet(doc, "Administrador: usuarios, suscripciones, catálogos, incidencias (MFA)")
    heading(doc, "9. Requisitos funcionales")
    body(doc, "Los 63 RF vigentes se detallan en 01_MyCar_Requerimientos_Funcionales_Maestro.xlsx. Resumen:")
    table = doc.add_table(rows=1, cols=4)
    table.style = "Table Grid"
    for i, h in enumerate(["Código", "Módulo", "Nombre", "Estado"]):
        table.rows[0].cells[i].text = h
    for item in rows:
        row = table.add_row().cells
        row[0].text = item["codigo"]
        row[1].text = str(item["modulo"] or "")
        row[2].text = str(item["nombre"] or "")
        row[3].text = ESTADO_IMP.get(item["codigo"], ("N/D",))[0]
    heading(doc, "10. Requisitos no funcionales")
    bullet(doc, "Seguridad: autenticación, OTP, MFA admin, anti-IDOR, almacenamiento privado")
    bullet(doc, "Usabilidad: Compose, navegación Inicio RF50")
    bullet(doc, "Compatibilidad: Android según minSdk del proyecto")
    bullet(doc, "Privacidad: documentos y fotos no públicos")
    bullet(doc, "Integridad: validaciones de placa/VIN/KM/fechas")
    bullet(doc, "Disponibilidad: depende de Render Free + Neon; no se declara porcentaje SLA inventado")
    heading(doc, "11. Dependencias y restricciones")
    bullet(doc, "Firebase FCM, Supabase Storage, correo OTP, Cloudflare Cron")
    bullet(doc, "Sandbox de pagos; secretos fuera del repositorio de documentación")
    heading(doc, "12. Criterios de aceptación")
    body(doc, "Cada RF se acepta con: implementación, validaciones, y evidencia de prueba cuando exista. No se acepta por afirmación sin evidencia.")
    heading(doc, "13. Glosario")
    bullet(doc, "BCE: Boundary-Control-Entity")
    bullet(doc, "OTP: One-Time Password")
    bullet(doc, "FCM: Firebase Cloud Messaging")
    bullet(doc, "TIVE: Tarjeta de Identificación Vehicular (datos documentales en app)")
    heading(doc, "14. Referencias")
    bullet(doc, "Excel maestro 63 RF; EA conciliados; diccionario MVP; migraciones Flyway")
    doc.save(path)
    return path


def gen_uml_arch():
    path_uml = OUT / "04_UML_y_Arquitectura" / "06_MyCar_Diagramas_UML.docx"
    doc = new_doc("Diagramas UML del Sistema", "Basados en código real")
    heading(doc, "1. Casos de uso (visión)")
    body(doc, "Actores: Visitante, Usuario, Administrador. Casos principales: registrar/iniciar sesión, gestionar vehículos, KM, mantenimientos, alertas, SOAT, licencia, TIVE, talleres, notificaciones, planes, administración.")
    (OUT / "11_Diagramas_Editables" / "Mermaid" / "casos_uso.mmd").write_text(
        """flowchart LR
  Visitante -->|RF01| Registro
  Usuario -->|RF02| Login
  Usuario --> Vehiculos
  Usuario --> Mantenimientos
  Usuario --> Alertas
  Usuario --> SOAT
  Usuario --> Licencia
  Usuario --> Notificaciones
  Admin -->|MFA| PanelAdmin
""",
        encoding="utf-8",
    )
    heading(doc, "2. Componentes")
    body(doc, "Android App → Retrofit → Spring Controllers → Services → DAO/JPA → PostgreSQL; Workers Cloudflare → endpoints internos cron; FCM; Supabase Storage.")
    (OUT / "11_Diagramas_Editables" / "Mermaid" / "componentes.mmd").write_text(
        """flowchart TB
  subgraph Android
    UI[Compose UI]
    VM[ViewModel]
    Repo[Repository]
    UI --> VM --> Repo
  end
  Repo -->|HTTPS JWT| API[Spring Boot API]
  API --> SVC[Services]
  SVC --> DB[(PostgreSQL Neon)]
  SVC --> SB[(Supabase Storage)]
  CF[Cloudflare Cron] -->|secreto cron| API
  API --> FCM[Firebase FCM]
""",
        encoding="utf-8",
    )
    heading(doc, "3. Despliegue")
    body(doc, "APK en dispositivos Android; API en Render; BD Neon; Storage Supabase; Cron Cloudflare; Push Firebase.")
    heading(doc, "4. Secuencias principales")
    for name, content in [
        (
            "seq_auth.mmd",
            "sequenceDiagram\n  Usuario->>App: login\n  App->>API: POST auth\n  API->>DB: validar\n  API-->>App: token\n  Note over Usuario,API: Admin puede requerir MFA TOTP",
        ),
        (
            "seq_vehiculo.mmd",
            "sequenceDiagram\n  Usuario->>App: registrar vehículo\n  App->>API: POST vehiculos\n  API->>API: validar cupo/placa/VIN\n  API->>DB: insert\n  API-->>App: 201",
        ),
        (
            "seq_mantenimiento.mmd",
            "sequenceDiagram\n  Usuario->>App: registrar mantenimiento\n  App->>API: POST mantenimientos\n  API->>DB: persistir REALIZADO\n  API-->>App: OK",
        ),
        (
            "seq_alertas.mmd",
            "sequenceDiagram\n  Cron->>API: evaluar alertas\n  API->>DB: actualizar estados\n  API->>Outbox: encolar push\n  API->>FCM: despachar",
        ),
        (
            "seq_soat.mmd",
            "sequenceDiagram\n  Usuario->>App: renovar SOAT\n  App->>API: PUT/POST soat\n  API->>API: resolver aseguradora OTRA sin recursión\n  API->>DB: historial\n  API-->>App: OK",
        ),
        (
            "seq_licencia.mmd",
            "sequenceDiagram\n  Usuario->>App: registrar/renovar licencia\n  App->>API: endpoints licencia\n  API->>DB: guardar + sync alertas\n  API-->>App: estados PROXIMA/PENDIENTE/VENCIDA",
        ),
        (
            "seq_elim_vehiculo.mmd",
            "sequenceDiagram\n  Usuario->>App: eliminar vehículo\n  App->>API: eliminación\n  API->>DB: baja/borrado controlado\n  API->>Outbox: evitar push fantasma\n  API-->>App: confirmación",
        ),
    ]:
        (OUT / "11_Diagramas_Editables" / "Mermaid" / name).write_text(content, encoding="utf-8")
        heading(doc, name.replace(".mmd", ""), level=2)
        body(doc, f"Fuente editable: 11_Diagramas_Editables/Mermaid/{name}")
        body(doc, content)
    heading(doc, "5. Interpretación técnica")
    body(doc, "Los diagramas omiten clases inventadas. Controllers listados en informe de arquitectura coinciden con backend/src/main/java.")
    doc.save(path_uml)

    path_arch = OUT / "04_UML_y_Arquitectura" / "07_MyCar_Arquitectura_Tecnica.docx"
    doc = new_doc("Arquitectura Técnica", "Kotlin · Compose · Spring Boot · PostgreSQL")
    heading(doc, "1. Visión")
    body(doc, "Arquitectura cliente-servidor en capas: Presentation (Compose) → ViewModel → Repository → Retrofit; Backend Controller → Service → persistencia; integraciones externas.")
    heading(doc, "2. Android")
    bullet(doc, "Kotlin + Jetpack Compose")
    bullet(doc, "ViewModel + Repository")
    bullet(doc, "Retrofit para API")
    bullet(doc, "applicationId com.mycar.app")
    heading(doc, "3. Backend")
    bullet(doc, "Java Spring Boot")
    bullet(doc, "Controllers REST (Auth, Vehículos, KM, Mantenimiento, Alertas, SOAT, Licencia, TIVE, Talleres, Planes, Notificaciones, Admin, Push, Cron)")
    bullet(doc, "Services de dominio y validación")
    bullet(doc, "Flyway en db/mvp V1–V50+")
    heading(doc, "4. Datos y archivos")
    bullet(doc, "PostgreSQL en Neon")
    bullet(doc, "Supabase Storage privado para fotos/documentos")
    heading(doc, "5. Mensajería y jobs")
    bullet(doc, "FCM + outbox")
    bullet(doc, "Cloudflare Workers/Cron: evaluación, push, keepalive")
    bullet(doc, "Correo OTP")
    heading(doc, "6. Seguridad")
    body(doc, "JWT/sesión, OTP, MFA TOTP admin, autorización por titularidad, endpoints internos con secreto cron, sin exponer secretos en esta documentación.")
    heading(doc, "7. Diagrama")
    body(doc, "Ver componentes.mmd en Diagramas_Editables.")
    doc.save(path_arch)
    return path_uml, path_arch


def parse_flyway_tables():
    mig = ROOT / "backend" / "src" / "main" / "resources" / "db" / "mvp"
    tables = {}
    for f in sorted(mig.glob("V*.sql")):
        text = f.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"CREATE TABLE(?: IF NOT EXISTS)?\s+([a-zA-Z0-9_\.]+)", text, re.I):
            t = m.group(1).split(".")[-1]
            tables.setdefault(t, {"migration": f.name, "columns": []})
        for m in re.finditer(r"ALTER TABLE\s+([a-zA-Z0-9_\.]+)\s+ADD COLUMN(?: IF NOT EXISTS)?\s+([a-zA-Z0-9_]+)\s+([^,\n;]+)", text, re.I):
            t = m.group(1).split(".")[-1]
            tables.setdefault(t, {"migration": f.name, "columns": []})
            tables[t]["columns"].append((m.group(2), m.group(3).strip()[:80], f.name))
    # columns from CREATE — rough
    for f in sorted(mig.glob("V*.sql")):
        text = f.read_text(encoding="utf-8", errors="ignore")
        for block in re.finditer(r"CREATE TABLE(?: IF NOT EXISTS)?\s+([a-zA-Z0-9_\.]+)\s*\((.*?)\);", text, re.I | re.S):
            t = block.group(1).split(".")[-1]
            body = block.group(2)
            for line in body.splitlines():
                line = line.strip().rstrip(",")
                if not line or line.upper().startswith(("CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK", "CREATE")):
                    continue
                parts = line.split()
                if len(parts) >= 2 and re.match(r"^[a-zA-Z_]", parts[0]):
                    tables.setdefault(t, {"migration": f.name, "columns": []})
                    tables[t]["columns"].append((parts[0], " ".join(parts[1:5])[:80], f.name))
    return tables


def gen_db():
    tables = parse_flyway_tables()
    path_x = OUT / "05_Base_de_Datos" / "08_MyCar_Diccionario_Datos.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "INDICE_TABLAS"
    ws.append(["Tabla", "Migración de origen", "N° columnas detectadas", "Notas"])
    style_header(ws, 1, 4)
    wd = wb.create_sheet("COLUMNAS")
    wd.append(["Tabla", "Columna", "Tipo/definición (extracto)", "Migración", "PK/FK (si declarado en SQL)"])
    style_header(wd, 1, 5)
    for t, meta in sorted(tables.items()):
        ws.append([t, meta["migration"], len(meta["columns"]), "Extraído de Flyway; no inventado"])
        for col, typ, mig in meta["columns"]:
            pk = "posible PK" if col.lower() in ("id", f"id_{t}") or col.lower().endswith("_id") and col.lower() == "id" else ""
            if col.lower() == "id":
                pk = "PK (convención)"
            if col.lower().endswith("_id") and col.lower() != "id":
                pk = "FK (convención nombre)"
            wd.append([t, col, typ, mig, pk])
    # copiar diccionario aprobado como hoja referencia si existe
    if SRC_DICT.exists():
        try:
            src = openpyxl.load_workbook(SRC_DICT, data_only=True)
            ref = wb.create_sheet("DICCIONARIO_MVP_APROBADO_REF")
            ref["A1"] = f"Referencia copiada conceptualmente desde {SRC_DICT.name} — ver archivo original en docs/db/mvp/"
            ref["A2"] = "Para no destruir objetos gráficos del original, el archivo aprobado se copia aparte."
            src.close()
            shutil.copy2(SRC_DICT, OUT / "05_Base_de_Datos" / "DICCIONARIO_MVP_APROBADO_ORIGINAL.xlsx")
        except Exception as e:
            ws.append(["ERROR_REF", str(e), 0, ""])
    wi = wb.create_sheet("MIGRACIONES", 1)
    wi.append(["Archivo", "Ruta"])
    style_header(wi, 1, 2)
    for f in sorted((ROOT / "backend" / "src" / "main" / "resources" / "db" / "mvp").glob("V*.sql")):
        wi.append([f.name, str(f.relative_to(ROOT))])
    autosize(ws)
    autosize(wd)
    wb.save(path_x)

    path_d = OUT / "05_Base_de_Datos" / "09_MyCar_Modelo_Base_Datos.docx"
    doc = new_doc("Modelo de Base de Datos", "PostgreSQL / Neon — Flyway db/mvp")
    heading(doc, "1. Esquema")
    body(doc, "Esquema principal MVP en migraciones V1–V50+. Motor PostgreSQL hospedado en Neon. No se modificó producción al documentar.")
    heading(doc, "2. Tablas detectadas desde Flyway")
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "Tabla"
    table.rows[0].cells[1].text = "Migración"
    table.rows[0].cells[2].text = "Cols (aprox)"
    for t, meta in sorted(tables.items())[:80]:
        r = table.add_row().cells
        r[0].text = t
        r[1].text = meta["migration"]
        r[2].text = str(len(meta["columns"]))
    heading(doc, "3. Integridad")
    body(doc, "PK/FK/CHECK definidos en SQL de migraciones (V1 esquema, V4 funciones/triggers, validaciones de placa/VIN, cupos, etc.). Ver archivos .sql.")
    heading(doc, "4. ER")
    er = """erDiagram
  USUARIO ||--o{ VEHICULO : posee
  VEHICULO ||--o{ MANTENIMIENTO : tiene
  VEHICULO ||--o{ ALERTA : genera
  VEHICULO ||--o| SOAT : documenta
  USUARIO ||--o| LICENCIA : tiene
  VEHICULO ||--o| TIVE : documenta
  USUARIO ||--o{ NOTIFICACION : recibe
"""
    (OUT / "11_Diagramas_Editables" / "Mermaid" / "er_modelo.mmd").write_text(er, encoding="utf-8")
    body(doc, "Diagrama ER simplificado (editable en Mermaid/er_modelo.mmd). Cardinalidades exactas según FK en migraciones.")
    body(doc, er)
    doc.save(path_d)
    return path_x, path_d


def collect_endpoints():
    java_root = ROOT / "backend" / "src" / "main" / "java"
    eps = []
    for f in java_root.rglob("*Controller.java"):
        text = f.read_text(encoding="utf-8", errors="ignore")
        class_m = re.search(r"class\s+(\w+)", text)
        cls = class_m.group(1) if class_m else f.stem
        base = ""
        bm = re.search(r'@RequestMapping\("([^"]+)"\)', text)
        if bm:
            base = bm.group(1)
        for m in re.finditer(
            r'@(Get|Post|Put|Patch|Delete)Mapping(\("([^"]*)"\)|\(value\s*=\s*"([^"]*)")?',
            text,
        ):
            method = m.group(1).upper()
            path = m.group(3) or m.group(4) or ""
            full = (base.rstrip("/") + "/" + path.lstrip("/")).replace("//", "/")
            if not full.startswith("/"):
                full = "/" + full
            auth = "autenticado"
            low = full.lower() + cls.lower()
            if "admin" in low:
                auth = "administrativo + MFA cuando aplique"
            if "localtest" in low or "keepalive" in low or "evaluacion" in low or "despacho" in low or "programada" in low:
                auth = "interno / secreto cron o test"
            if "registration" in low or "verification" in low or "recovery" in low or "authentication" in cls.lower():
                if method == "POST" and ("registro" in low or "login" in low or "recuper" in low or "verif" in low or path == "" or "auth" in low):
                    auth = "público o semi-público según endpoint"
            eps.append((method, full, cls, auth, f.name))
    return eps


def gen_api_sec():
    eps = collect_endpoints()
    path_api = OUT / "06_API_y_Seguridad" / "10_MyCar_Documentacion_API.docx"
    doc = new_doc("Documentación API REST", "Endpoints vigentes — sin secretos")
    heading(doc, "1. Convenciones")
    bullet(doc, "Base URL de producción: servicio Render del proyecto (no se publican tokens)")
    bullet(doc, "Autenticación: Bearer/sesión según implementación Authentication")
    bullet(doc, "Errores: controladores Errores* + códigos HTTP 4xx/5xx")
    bullet(doc, "Ejemplos anonimizados: {\"placa\":\"ABC123\",\"correo\":\"usuario@example.com\"}")
    heading(doc, "2. Catálogo de endpoints (extraído de Controllers)")
    table = doc.add_table(rows=1, cols=5)
    table.style = "Table Grid"
    for i, h in enumerate(["Método", "Ruta", "Controller", "Auth", "Archivo"]):
        table.rows[0].cells[i].text = h
    for method, full, cls, auth, fname in eps[:400]:
        r = table.add_row().cells
        r[0].text = method
        r[1].text = full
        r[2].text = cls
        r[3].text = auth
        r[4].text = fname
    heading(doc, "3. Notas")
    body(doc, "No se documentan endpoints eliminados como vigentes. LocalTest solo para ambientes de prueba. Cron endpoints requieren secreto de operación no incluido aquí.")
    doc.save(path_api)

    path_sec = OUT / "06_API_y_Seguridad" / "11_MyCar_Seguridad_y_Privacidad.docx"
    doc = new_doc("Seguridad y Privacidad", "Controles reales — sin certificaciones inventadas")
    heading(doc, "1. Autenticación y sesión")
    bullet(doc, "Registro + OTP correo")
    bullet(doc, "Login con roles")
    bullet(doc, "MFA TOTP para administración")
    bullet(doc, "Logout y recuperación")
    heading(doc, "2. Autorización e IDOR")
    body(doc, "Los recursos de vehículo, SOAT, TIVE, licencia, mantenimientos y fotos se autorizan por titularidad. Acceso cruzado entre usuarios debe denegarse. Pruebas IDOR ejecutadas en auditorías previas donde hay evidencia en docs/cierre.")
    heading(doc, "3. Datos sensibles")
    bullet(doc, "Documentos y fotos en Supabase privado")
    bullet(doc, "Campos SOAT cifrados según migración V28")
    bullet(doc, "Tokens FCM asociados a dispositivo/usuario")
    heading(doc, "4. Endpoints internos")
    body(doc, "Evaluación/despacho/keepalive protegidos por secreto de cron. Este documento no incluye el valor del secreto.")
    heading(doc, "5. Riesgos residuales")
    bullet(doc, "Render Free: cold start / disponibilidad variable")
    bullet(doc, "E2E push KM periódico: evidencia pendiente de ciclo natural")
    bullet(doc, "Sin certificación ISO/PCI declarada")
    heading(doc, "6. Controles verificados vs pendientes")
    bullet(doc, "Verificados: OTP, MFA admin, separación usuarios en flujos auditados, fix SOAT OTRA")
    bullet(doc, "Pendientes: recepción E2E push KM en fecha programada; ampliar evidencias multiusuario push más allá de casos ya observados")
    doc.save(path_sec)
    return path_api, path_sec


def gen_manuals():
    path_u = OUT / "07_Manuales" / "12_MyCar_Manual_Usuario.docx"
    doc = new_doc("Manual de Usuario", "Guía paso a paso — sin capturas inventadas")
    heading(doc, "1. Instalación")
    body(doc, "Instalar la APK release firmada proporcionada por el equipo (p.ej. MyCar-1.0.30-vc102-release.apk o 1.0.31-vc103). Origen: entregas locales del proyecto. No se inventan capturas de pantalla.")
    steps = [
        ("Registro", "Abrir app → Registrarse → completar datos → recibir OTP → verificar."),
        ("Login", "Ingresar correo y contraseña. Si es admin, completar MFA cuando se solicite."),
        ("Inicio", "Ver resumen: alertas, talleres, mantenimientos. En 1.0.31 cada bloque muestra máximo 3 ítems priorizando vencidas."),
        ("Vehículos", "Registrar vehículo (placa/VIN). Respetar límite Free/Premium. Marcar principal. Activar/inactivar."),
        ("Kilometraje", "Actualizar lectura. Consultar historial. Configurar recordatorios DIARIO…MENSUAL."),
        ("Mantenimiento", "Registrar servicio realizado, consultar, modificar o anular."),
        ("Alertas", "Programar, consultar estados, atender."),
        ("Licencia", "Registrar/renovar licencia y revisar estados de vencimiento."),
        ("SOAT", "Registrar aseguradora (o OTRA), vigencia, documentos privados, renovar."),
        ("TIVE", "Registrar/consultar/actualizar datos permitidos; evidencia opcional."),
        ("Talleres", "Alta, favoritos, contacto WhatsApp si autoriza."),
        ("Fotos y documentos", "Subir foto perfil/vehículo; formatos válidos; almacenamiento privado."),
        ("Notificaciones", "Bandeja interna; preferencias push; conceder permiso FCM en Android."),
        ("Planes", "Consultar Free/Premium; solicitar trial 14 días o premium académico (sandbox, sin pago real)."),
        ("PDF", "Exportar historial de mantenimientos y compartir información pública permitida."),
        ("Perfil y cierre", "Actualizar datos, contraseña, foto; cerrar sesión."),
    ]
    for i, (t, d) in enumerate(steps, 2):
        heading(doc, f"{i}. {t}")
        body(doc, d)
    doc.save(path_u)

    path_a = OUT / "07_Manuales" / "13_MyCar_Manual_Administrador.docx"
    doc = new_doc("Manual del Administrador", "MFA · usuarios · suscripciones · soporte")
    heading(doc, "1. Acceso")
    body(doc, "Iniciar sesión con cuenta rol ADMINISTRADOR. Configurar y usar MFA TOTP antes de acciones sensibles.")
    heading(doc, "2. Usuarios")
    body(doc, "Consultar usuarios; gestionar suspensión administrativa según política.")
    heading(doc, "3. Suscripciones")
    body(doc, "Supervisar solicitudes Premium sandbox; aprobar/rechazar; trial 14 días. No hay cobro real.")
    heading(doc, "4. Catálogos")
    body(doc, "Administrar tipos de mantenimiento (RF62) y catálogo de aseguradoras SOAT.")
    heading(doc, "5. Soporte VIN / incidencias")
    body(doc, "Atender incidencias generales y solicitudes de corrección VIN/TIVE (RF61, RF66).")
    heading(doc, "6. Auditoría y seguridad")
    body(doc, "Registrar operaciones sensibles; no compartir secretos; MFA obligatorio.")
    doc.save(path_a)
    return path_u, path_a


def gen_deploy_release(rows):
    path_d = OUT / "08_Despliegue" / "14_MyCar_Despliegue_y_Operacion.docx"
    doc = new_doc("Despliegue y Operación", "Android · Render · Neon · Supabase · Firebase · Cloudflare")
    heading(doc, "1. Requisitos")
    bullet(doc, "JDK y Android SDK para build release")
    bullet(doc, "Credenciales de firma release (no incluidas)")
    bullet(doc, "Variables de entorno backend en Render (nombres, no valores)")
    heading(doc, "2. Android")
    bullet(doc, "applicationId: com.mycar.app")
    bullet(doc, "1.0.30 / versionCode 102 — SHA256 A9B553C4F41034FEBEE1EC00610A2FDA04BD6C5A7C215717E7B2731982E0EFCD")
    bullet(doc, "1.0.31 / versionCode 103 — SHA256 C32A528B0CCF80816E5395E4C49C6A8A111A59343D67A40F082F8255106FA7E6 (incluye límite 3 ítems Inicio)")
    heading(doc, "3. Backend")
    bullet(doc, "Spring Boot en Render; Docker según configuración del repo")
    bullet(doc, "Flyway db/mvp")
    bullet(doc, "Health/keepalive para cold start")
    heading(doc, "4. Servicios")
    bullet(doc, "Neon PostgreSQL")
    bullet(doc, "Supabase Storage privado")
    bullet(doc, "Firebase FCM")
    bullet(doc, "Cloudflare Cron: eval, push, keepalive")
    heading(doc, "5. Variables de entorno (nombres)")
    body(doc, "Ejemplos de nombres (valores omitidos): DATABASE_URL, JWT/secretos de sesión, MYCAR_CRON_SECRET, claves Supabase service, Firebase credentials path, SMTP/OTP. Nunca pegar valores reales en documentación.")
    heading(doc, "6. Rollback y fallas")
    body(doc, "Revertir deploy Render al commit previo validado; reinstalar APK anterior; revisar logs Render; no ejecutar migraciones destructivas ad hoc.")
    heading(doc, "7. Publicación GitHub")
    body(doc, "No se crea GitHub Release en esta tarea de documentación. PR de Inicio (ui/inicio-resumen-tres-items / #60) debe verificarse en remoto; la funcionalidad está en APK 1.0.31 local documentada.")
    doc.save(path_d)

    path_r = OUT / "10_Release_y_Cambios" / "17_MyCar_Informe_Estado_Release.docx"
    doc = new_doc("Informe de Estado de Release", "Distinción candidata / validada / publicada")
    heading(doc, "1. Identificación")
    bullet(doc, "Android documentada: 1.0.30 vc102 (primaria solicitada) + nota 1.0.31 vc103")
    bullet(doc, "SHA 1.0.30 verificado localmente: A9B553C4…E0EFCD")
    bullet(doc, "SHA 1.0.31 verificado localmente: C32A528B…6FA7E6")
    bullet(doc, "Worktree docs: MyCar-hardening-1027 @ 925b424 (docs cierre)")
    bullet(doc, "SOAT OTRA fix tip documentado: ~7b406c3 / rama fix relacionada")
    heading(doc, "2. Clasificación")
    body(doc, "RELEASE CANDIDATA: artefactos APK locales 1.0.30/1.0.31 y backend con fixes recientes.")
    body(doc, "RELEASE VALIDADA: módulos con evidencia en docs/cierre y pruebas; KM push E2E aún pendiente → no declarar validación total.")
    body(doc, "RELEASE PUBLICADA: no afirmar GitHub Release pública en esta entrega (no ejecutada).")
    heading(doc, "3. PR / pendientes")
    bullet(doc, "Funcionalidad resumen Inicio máx. 3: presente en 1.0.31; no incluida en 1.0.30")
    bullet(doc, "E2E push KM periódico: pendiente ciclo (p.ej. 2026-11-30 00:00 Lima para caso Fran documentado)")
    heading(doc, "4. Recomendación")
    body(doc, "Publicar solo tras cerrar evidencia pendiente acordada por el equipo y autorización humana de deploy/release.")
    doc.save(path_r)

    path_h = OUT / "10_Release_y_Cambios" / "18_MyCar_Historial_de_Cambios.docx"
    doc = new_doc("Historial de Cambios", "Solo cambios con evidencia")
    heading(doc, "1. Criterio")
    body(doc, "Se listan hitos respaldados por migraciones, APKs en entregas locales o documentos en docs/. No se inventan fechas sin evidencia.")
    heading(doc, "2. Hitos (evidencia en repo/artefactos)")
    hitos = [
        "MVP inicial: autenticación, vehículos, KM, mantenimientos (V1–V22 approx)",
        "Talleres V20–V21; notificaciones internas V23; push/outbox V24–V25",
        "SOAT V27–V28–V44; licencia V29–V30; TIVE V32–V35; MFA admin V31",
        "Recordatorios KM V37 (alias RF43 código = RF44 Excel)",
        "Planes sandbox V46–V49; baja lógica/eliminación vehículo V50",
        "Fotos privadas V36; soporte VIN V33–V34",
        "APKs progresivas en %LOCALAPPDATA%\\MyCar\\entregas (TIVE, fotos, RF40, cuentas, alertas/planes, hotfixes, 1.0.30 logo, 1.0.31 inicio×3)",
        "Fix SOAT OTRA recursión (AseguradoraCatalogoService) documentado en cierre",
        "Logo definitivo en launcher Android (1.0.30+)",
        "Resumen Inicio límite 3 (1.0.31)",
    ]
    for h in hitos:
        bullet(doc, h)
    doc.save(path_h)
    return path_d, path_r, path_h


def gen_tests_trace(rows):
    path_t = OUT / "09_Pruebas_y_Trazabilidad" / "15_MyCar_Plan_y_Resultados_Pruebas.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "PLAN_PRUEBAS"
    headers = ["ID", "Módulo", "RF", "Tipo", "Descripción", "Resultado real", "Evidencia", "Notas"]
    ws.append(headers)
    style_header(ws, 1, len(headers))
    cases = [
        ("TP-AUTH-01", "Auth", "RF01-RF06", "E2E/API", "Registro OTP login logout", "EJECUTADO EN CICLOS PREVIOS", "docs/cierre / historial", "No reinventar %"),
        ("TP-VEH-01", "Vehículos", "RF08-RF13", "API/Android", "Alta cupo Free/Premium", "EJECUTADO EN CICLOS PREVIOS", "docs/vehiculos", ""),
        ("TP-KM-01", "KM", "RF14-RF16", "API", "Actualizar/corregir KM", "EJECUTADO EN CICLOS PREVIOS", "código+guías", ""),
        ("TP-KM-02", "KM push", "RF44", "E2E", "Recepción push recordatorio periódico", "PENDIENTE", "caso Fran DIARIO ACTIVO — ciclo natural", "NO declarar PASS"),
        ("TP-MAN-01", "Mant.", "RF17-RF21", "API/Android", "CRUD/anulación", "EJECUTADO EN CICLOS PREVIOS", "EA RF17+", ""),
        ("TP-ALE-01", "Alertas", "RF22-RF24", "API/Cron", "Eval y atención", "EJECUTADO EN CICLOS PREVIOS", "docs alertas", ""),
        ("TP-SOAT-01", "SOAT", "RF31-RF32", "API", "OTRA sin recursión", "VERIFICADO post-fix", "cierre SOAT / 7b406c3", ""),
        ("TP-LIC-01", "Licencia", "RF51-RF52", "E2E parcial", "Umbrales y renovación", "PARCIAL", "auditoría licencia", "renovación requiere vencida"),
        ("TP-PUSH-01", "Push global", "RF48", "Ops read-only", "Outbox multiusuario", "OBSERVADO", "OMITIDO sin_tokens/sin_entrega frecuente", "No PASS global todos usuarios"),
        ("TP-INI-01", "Inicio", "RF50", "Unit/UI", "Máx 3 ítems", "VERIFICADO EN 1.0.31", "ReglasResumenInicioTest + APK", "No en 1.0.30"),
        ("TP-IDOR-01", "Seguridad", "varios", "API", "Acceso cruzado denegado", "EJECUTADO EN AUDITORÍAS", "docs seguridad", ""),
        ("TP-MFA-01", "Admin", "RF58+", "E2E", "MFA TOTP", "EJECUTADO EN CICLOS PREVIOS", "APK MFA admins", ""),
        ("TP-PDF-01", "PDF", "RF27", "API", "Export historial", "EJECUTADO EN CICLOS PREVIOS", "ExportarHistorialPdfController", ""),
        ("TP-ELIM-01", "Vehículo", "RF65", "API", "Eliminación + anti push fantasma", "IMPLEMENTADO — evidenciar regresión", "EliminacionVehiculoController", "Pruebas pendientes ampliadas"),
    ]
    for c in cases:
        ws.append(list(c))
        r = ws.max_row
        for i in range(1, 9):
            ws.cell(r, i).border = THIN
            ws.cell(r, i).alignment = Alignment(wrap_text=True)
        if "PENDIENTE" in c[5]:
            ws.cell(r, 6).fill = FILL_WARN
        elif "VERIFICADO" in c[5] or "EJECUTADO" in c[5]:
            ws.cell(r, 6).fill = FILL_OK
    autosize(ws)
    wb.save(path_t)

    path_m = OUT / "09_Pruebas_y_Trazabilidad" / "16_MyCar_Matriz_Trazabilidad.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "TRAZABILIDAD"
    headers = ["RF", "RN (ref)", "EA", "Diagrama BCE", "Código", "Test", "Resultado", "Evidencia"]
    ws.append(headers)
    style_header(ws, 1, 8)
    for item in rows:
        code = item["codigo"]
        est, evid, clase = ESTADO_IMP.get(code, ("N/D", "", ""))
        ws.append(
            [
                code,
                f"Módulo {item['modulo']} en 04_RN",
                f"Ver 02_EA hojas {code}-EAxx si existen",
                f"03_BCE / {code}",
                clase,
                f"15_Plan pruebas módulo {code}",
                est,
                evid,
            ]
        )
        r = ws.max_row
        for i in range(1, 9):
            ws.cell(r, i).border = THIN
            ws.cell(r, i).alignment = Alignment(wrap_text=True)
        if "PENDIENTES" in est:
            ws.cell(r, 7).fill = FILL_WARN
        else:
            ws.cell(r, 7).fill = FILL_OK
    autosize(ws)
    wb.save(path_m)
    return path_t, path_m


def gen_index_manifest(files):
    path_i = OUT / "00_INDICE_GENERAL_DOCUMENTACION.docx"
    doc = new_doc("Índice General de Documentación", "Mapa de la entrega final MyCar")
    heading(doc, "1. Propósito")
    body(doc, "Este índice describe cada entregable, su ubicación y relación con los demás. La fuente de verdad de RF es el Excel maestro de 63 RF; las reglas de negocio prevalecen sobre README históricos.")
    heading(doc, "2. Inventario")
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    table.rows[0].cells[0].text = "Archivo"
    table.rows[0].cells[1].text = "Carpeta"
    table.rows[0].cells[2].text = "Contenido / relación"
    descripciones = {
        "01_MyCar_Requerimientos_Funcionales_Maestro.xlsx": "63 RF con fichas + hojas BCE originales",
        "02_MyCar_Escenarios_Alternativos.xlsx": "EA conciliados + matriz",
        "03_MyCar_Diagramas_BCE.xlsx": "BCE por RF + enlaces PlantUML/Mermaid",
        "04_MyCar_Reglas_de_Negocio.docx": "RN por módulos A–N",
        "05_MyCar_Especificacion_SRS.docx": "SRS académico",
        "06_MyCar_Diagramas_UML.docx": "UML + interpretación",
        "07_MyCar_Arquitectura_Tecnica.docx": "Arquitectura real",
        "08_MyCar_Diccionario_Datos.xlsx": "Tablas/columnas Flyway",
        "09_MyCar_Modelo_Base_Datos.docx": "Modelo y ER",
        "10_MyCar_Documentacion_API.docx": "Endpoints controllers",
        "11_MyCar_Seguridad_y_Privacidad.docx": "Controles y riesgos",
        "12_MyCar_Manual_Usuario.docx": "Manual usuario",
        "13_MyCar_Manual_Administrador.docx": "Manual admin",
        "14_MyCar_Despliegue_y_Operacion.docx": "Ops",
        "15_MyCar_Plan_y_Resultados_Pruebas.xlsx": "Plan/resultados reales",
        "16_MyCar_Matriz_Trazabilidad.xlsx": "RF→código→test",
        "17_MyCar_Informe_Estado_Release.docx": "Estado release",
        "18_MyCar_Historial_de_Cambios.docx": "Historia evidenciada",
    }
    for p in files:
        r = table.add_row().cells
        r[0].text = p.name
        try:
            r[1].text = str(p.parent.relative_to(OUT))
        except Exception:
            r[1].text = str(p.parent)
        r[2].text = descripciones.get(p.name, "Anexo / soporte")
    heading(doc, "3. Matriz de versiones")
    bullet(doc, "Documentación alineada a MyCar 1.0.30 vc102; diferencias 1.0.31 explicitadas")
    bullet(doc, "No afirmar PR#60 dentro de APK 1.0.30")
    doc.save(path_i)

    path_m = OUT / "MANIFIESTO_ENTREGA.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "MANIFIESTO"
    ws.append(["Archivo", "Ubicación", "Versión doc", "Estado", "Fecha", "Observaciones"])
    style_header(ws, 1, 6)
    for p in files + [path_i]:
        if not p.exists():
            continue
        ws.append(
            [
                p.name,
                str(p.relative_to(OUT)) if OUT in p.parents or p.parent == OUT else str(p),
                VER_DOC,
                "GENERADO",
                FECHA,
                "Sin secretos; basado en fuentes del repo",
            ]
        )
    autosize(ws)
    wb.save(path_m)
    return path_i, path_m


def gen_pdfs(files):
    out_dir = OUT / "12_PDF_Finales"
    # PDF índice ejecutivo
    pdf_path = out_dir / "00_INDICE_Y_RESUMEN_ENTREGA.pdf"
    styles = getSampleStyleSheet()
    title = ParagraphStyle("T", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=16)
    body_s = ParagraphStyle("B", parent=styles["Normal"], fontName="Helvetica", fontSize=10, leading=14)
    story = [
        Paragraph("MyCar — Documentación Completa Final", title),
        Spacer(1, 0.3 * cm),
        Paragraph(f"Fecha: {FECHA} · Versión doc {VER_DOC}", body_s),
        Paragraph(f"Aplicación: {APP_DOC}", body_s),
        Spacer(1, 0.4 * cm),
        Paragraph(
            "Este PDF resume la entrega. Los documentos editables Word/Excel son la fuente primaria. "
            "63 RF vigentes (RF26/49/57 absorbidos). RF44 Excel = recordatorios KM = alias código RF43.",
            body_s,
        ),
        Spacer(1, 0.4 * cm),
    ]
    data = [["Archivo", "Ubicación"]]
    for p in files:
        if p.exists():
            try:
                rel = str(p.relative_to(OUT))
            except Exception:
                rel = str(p)
            data.append([p.name[:60], rel[:70]])
    t = Table(data, colWidths=[8 * cm, 9 * cm])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    story.append(t)
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph("Limitaciones explícitas", styles["Heading2"]))
    story.append(Paragraph("- E2E push KM periódico: PENDIENTE", body_s))
    story.append(Paragraph("- Inicio máx.3: en APK 1.0.31, no en 1.0.30", body_s))
    story.append(Paragraph("- Sin GitHub Release publicada en esta tarea", body_s))
    story.append(Paragraph("- Sin secretos ni valores de entorno", body_s))
    SimpleDocTemplate(str(pdf_path), pagesize=A4, title="MyCar Documentación").build(story)

    # PDF release
    pdf2 = out_dir / "17_MyCar_Informe_Estado_Release.pdf"
    story2 = [
        Paragraph("Informe Estado Release — MyCar", title),
        Paragraph("RELEASE CANDIDATA (artefactos locales). Validación total NO cerrada (KM push E2E pendiente).", body_s),
        Paragraph("1.0.30 SHA256 A9B553C4F41034FEBEE1EC00610A2FDA04BD6C5A7C215717E7B2731982E0EFCD", body_s),
        Paragraph("1.0.31 SHA256 C32A528B0CCF80816E5395E4C49C6A8A111A59343D67A40F082F8255106FA7E6", body_s),
        Paragraph("No confundir RELEASE CANDIDATA / VALIDADA / PUBLICADA.", body_s),
    ]
    SimpleDocTemplate(str(pdf2), pagesize=A4).build(story2)

    # PDF reglas resumen
    pdf3 = out_dir / "04_MyCar_Reglas_de_Negocio_Resumen.pdf"
    story3 = [
        Paragraph("Reglas de Negocio — Resumen ejecutivo", title),
        Paragraph("Documento completo editable: 02_Reglas_de_Negocio/04_MyCar_Reglas_de_Negocio.docx", body_s),
        Paragraph("Módulos: Auth, Vehículos, KM (RF44), Mantenimientos, Alertas, SOAT (OTRA), Licencia (30/7/+15), TIVE, Talleres, Planes sandbox, Docs privados, PDF, Notificaciones/FCM/outbox, Admin MFA.", body_s),
    ]
    SimpleDocTemplate(str(pdf3), pagesize=A4).build(story3)
    return [pdf_path, pdf2, pdf3]


def make_zip():
    zpath = ROOT / "MyCar_Documentacion_Completa_Final.zip"
    if zpath.exists():
        zpath.unlink()
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in OUT.rglob("*"):
            if f.is_file():
                zf.write(f, arcname=str(Path("ENTREGA_DOCUMENTACION_FINAL_MYCAR") / f.relative_to(OUT)))
    return zpath


def main():
    print("Cargando índice 63 RF...")
    rows = load_indice_rf()
    assert len(rows) == 63, len(rows)
    print("OK", len(rows), "RF")

    files = []
    print("01 RF...")
    files.append(gen_01_rf(rows))
    print("02 EA...")
    files.append(gen_02_ea())
    # copy EA also noted in structure
    print("03 BCE...")
    files.append(gen_03_bce(rows))
    print("04 RN...")
    files.append(gen_04_rn(rows))
    print("05 SRS...")
    files.append(gen_05_srs(rows))
    print("06-07 UML/Arch...")
    files.extend(gen_uml_arch())
    print("08-09 DB...")
    files.extend(gen_db())
    print("10-11 API/Sec...")
    files.extend(gen_api_sec())
    print("12-13 Manuals...")
    files.extend(gen_manuals())
    print("14/17/18 Deploy release...")
    files.extend(gen_deploy_release(rows))
    print("15-16 Tests...")
    files.extend(gen_tests_trace(rows))
    print("Índice + manifiesto...")
    idx, man = gen_index_manifest(files)
    files.append(idx)
    files.append(man)
    print("PDFs...")
    files.extend(gen_pdfs(files))
    # Also place copy of 02 into expected name already done
    print("ZIP...")
    z = make_zip()
    print("ZIP", z)
    print("DONE files", sum(1 for f in files if Path(f).exists()))
    for f in files:
        p = Path(f)
        if p.exists():
            print(" -", p)


if __name__ == "__main__":
    main()
