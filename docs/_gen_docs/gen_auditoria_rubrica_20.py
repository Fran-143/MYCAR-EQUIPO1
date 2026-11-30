# -*- coding: utf-8 -*-
"""Auditoría rúbrica 20 puntos MyCar — solo documentación, sin alterar código."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(r"C:\Proyectos\MyCar-hardening-1027")
OUT = ROOT / "ENTREGA_RUBRICA_FINAL_MYCAR"
FECHA = "2026-11-29"
# Puntajes SOLO de la rúbrica
# C1: 2/1.5/1/0.5/0  C2: igual  C3: 5/4/2/0.5/0  C4: igual  C5: 4/2.5/1/0.5/0  C6: 2/1/0.5/0 (condicionado)

THIN = Border(
    left=Side(style="thin", color="B0B0B0"),
    right=Side(style="thin", color="B0B0B0"),
    top=Side(style="thin", color="B0B0B0"),
    bottom=Side(style="thin", color="B0B0B0"),
)
H = PatternFill("solid", fgColor="1F4E79")
OK = PatternFill("solid", fgColor="C6EFCE")
WARN = PatternFill("solid", fgColor="FFEB9C")
BAD = PatternFill("solid", fgColor="FFC7CE")
HF = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
NF = Font(name="Calibri", size=10)


def style_header(ws, row, n):
    for c in range(1, n + 1):
        cell = ws.cell(row, c)
        cell.fill = H
        cell.font = HF
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.border = THIN


def autosize(ws, max_w=55):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        w = 12
        for cell in col[:60]:
            if cell.value:
                w = min(max_w, max(w, len(str(cell.value)) + 2))
        ws.column_dimensions[letter].width = w


def set_run(run, size=11, bold=False):
    run.font.name = "Arial"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    run.font.size = Pt(size)
    run.bold = bold


def cover(doc, title):
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = t.add_run("MyCar")
    set_run(r, 26, True)
    t2 = doc.add_paragraph()
    t2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = t2.add_run(title)
    set_run(r2, 16, True)
    m = doc.add_paragraph()
    m.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rm = m.add_run(
        f"Auditoría académica · {FECHA}\n"
        "Sin modificación de código · Sin deploy · Sin secretos\n"
        "Fuentes: hardening-1027, docs/cierre, LIVE health/worker"
    )
    set_run(rm, 11)
    doc.add_page_break()


# ---------- Matriz filas ----------
# puntaje estimado sustentable usando SOLO niveles de rúbrica
FILAS = [
    # C1
    {
        "criterio": "1. Pruebas de software y seguridad",
        "max": 2,
        "req": "Integración testing+seguridad; herramientas; taller testing 60%; taller seguridad 70%; observaciones; reporte seguridad; evidencias en desarrollo",
        "estado": "PARCIAL — suites reales fuertes; % talleres y reporte unificado incompletos",
        "evidencia": "118 tests Java; 44 tests Android; MockMvc IT; IdorCruzadoUsuariosTest 11 PASS; docs/cierre MATRIZ/VALIDACION 1.0.29; ENTREGA_SOAT_SEGURIDAD_F1; scripts/idor_http_aislado.ps1",
        "archivo": "backend/src/test/**; android/app/src/test/**; docs/cierre/*; docs/ENTREGA_SOAT_SEGURIDAD_F1.md",
        "prueba": "Suite local documentada 108–127 run / 0 fail (cierre 1.0.29); IDOR HTTP LIVE no ejecutado; E2E push KM periódico PENDIENTE",
        "obs": "Conceptos y herramientas SÍ. Porcentajes 60%/70% de talleres: PENDIENTE DE EVIDENCIA HISTÓRICA datada. Reporte seguridad fragmentado.",
        "brecha": "Falta expediente único de talleres + reporte seguridad detallado + evidencias E2E/IDOR HTTP si el docente las exige",
        "accion": "Compilar expediente Testing/Seguridad con fechas, % sobre base definida, observaciones levantadas/cerradas; capturas de corridas Maven/Gradle",
        "prio": "P0",
        "resp": "QA + Seguridad (equipo)",
        "pts": 1.5,
    },
    {
        "criterio": "1 · detalle Testing unitario/IT",
        "max": 2,
        "req": "Conceptos Testing + herramientas aplicadas al proyecto",
        "estado": "CUMPLE",
        "evidencia": "JUnit5 + Spring Boot Test + MockMvc + H2; Android JUnit",
        "archivo": "backend/pom.xml spring-boot-starter-test; *IntegrationTest.java",
        "prueba": "Corridas documentadas en docs/cierre",
        "obs": "Herramientas atribuidas solo si presentes: SÍ JUnit/MockMvc/H2. No Mockito forzado si no aparece en todos.",
        "brecha": "Evidencia de taller 60% no empaquetada",
        "accion": "Exportar surefire/gradle test reports a 01_Testing_y_Seguridad/",
        "prio": "P1",
        "resp": "Backend/Android",
        "pts": 1.5,
    },
    {
        "criterio": "1 · detalle Seguridad",
        "max": 2,
        "req": "OTP, MFA, IDOR, roles, endpoints, validación, Supabase privado, FCM, sesión",
        "estado": "CUMPLE EN CÓDIGO / PARCIAL EN REPORTE",
        "evidencia": "Security + OTP + MFA TOTP + IDOR unitario + SOAT cifrado + Supabase privado + gate cron secret",
        "archivo": "MfaController; Verification*; IdorCruzadoUsuariosTest; V28; PushSecurityConfiguration",
        "prueba": "IDOR unitario APROBADO; IDOR HTTP aislado PENDIENTE",
        "obs": "No inventar campaña live PASS",
        "brecha": "Reporte detallado unificado de pruebas de seguridad",
        "accion": "Redactar informe seguridad consolidado citando tests y resultados reales",
        "prio": "P0",
        "resp": "Seguridad",
        "pts": 1.5,
    },
    # C2
    {
        "criterio": "2. Despliegue del proyecto",
        "max": 2,
        "req": "Despliegue Java; Maven; servidor; soporte; taller 80%; deploy funcional; retroalimentación; observaciones levantadas",
        "estado": "PARCIAL ALTO — deploy LIVE verificado; expediente taller 80% incompleto",
        "evidencia": "pom.xml Java 21; mvnw; Dockerfile multi-stage Maven→JRE; Render SPRING_PROFILES neon,render; GET /actuator/health → 200 UP (2026-11-29 auditoría)",
        "archivo": "Dockerfile; backend/pom.xml; application-render.properties; docs/cierre/PLAN_DEPLOY*",
        "prueba": "Health LIVE UP liveness+readiness; Worker apunta a mycar-backend-1dxi.onrender.com",
        "obs": "% 80% taller despliegue: PENDIENTE DE EVIDENCIA HISTÓRICA. Observaciones del profesor: no halladas como expediente formal en repo.",
        "brecha": "Documentar procedimiento Maven+Docker+Render + capturas dashboard + bitácora observaciones",
        "accion": "Carpeta 02 con guía build `mvn -B package`, docker build, checklist Render, capturas humanas",
        "prio": "P0",
        "resp": "DevOps",
        "pts": 1.5,
    },
    # C3 — PRIORITARIO
    {
        "criterio": "3. Monitoreo del proyecto",
        "max": 5,
        "req": "Logs estructurados; niveles; herramienta monitoreo rendimiento/salud; métricas clave; plan documentado",
        "estado": "INCOMPLETO / PARCIAL BAJO-MEDIO",
        "evidencia": "Actuator health ONLY expuesto; liveness/readiness en render; SLF4J Logger info/warn/error en push/cron/mail; keepalive cron; logs plataforma Render (no controlados por app)",
        "archivo": "pom actuator; application-*.properties management.endpoints=health; OutboxPushWorker; Evaluacion* ; KeepAliveController",
        "prueba": "Health LIVE 200 {status:UP,groups:[liveness,readiness]} — verificado en auditoría. Sin metrics/prometheus.",
        "obs": "SLF4J ≠ logs estructurados (no JSON/MDC normalizado). Sin micrometer metrics endpoint. Sin plan de monitoreo con umbrales/escalamiento.",
        "brecha": "Logs estructurados + métricas (outbox/FCM/HTTP/cron) + herramienta más allá de health + PLAN_MONITOREO.docx",
        "accion": "P0: plan + health dashboard evidencia; P0 técnico (con autorización): JSON logging + micrometer/prometheus o panel documentado + métricas outbox",
        "prio": "P0",
        "resp": "Backend + Ops",
        "pts": 2,
    },
    {
        "criterio": "3 · Logs estructurados",
        "max": 5,
        "req": "Estructura definida consistente (p.ej. JSON/campos normalizados); sin secretos",
        "estado": "NO CUMPLE estándar (logs textuales SLF4J)",
        "evidencia": "log.info/warn con mensajes legibles; sin logback-spring.json / LogstashEncoder hallado",
        "archivo": "backend/src/main/java/**/*.java LoggerFactory",
        "prueba": "Búsqueda resources/*log*: sin logback-spring.xml estructurado",
        "obs": "Niveles SÍ usados. Estructura NO.",
        "brecha": "Implementar layout estructurado + correlación requestId (autorización previa)",
        "accion": "Propuesta técnica — no implementar sin OK",
        "prio": "P0",
        "resp": "Backend",
        "pts": 2,
    },
    {
        "criterio": "3 · Herramienta monitoreo",
        "max": 5,
        "req": "Herramienta de rendimiento y salud configurada y funcionando",
        "estado": "HERRAMIENTA PARCIAL: Actuator health CONFIGURADA y FUNCIONANDO; sin APM/métricas",
        "evidencia": "management.endpoints.web.exposure.include=health; probes enabled render",
        "archivo": "application-render.properties",
        "prueba": "LIVE health UP",
        "obs": "Distinción: INSTALADA(actuator) CONFIGURADA(health) FUNCIONANDO(UP). No hay Prometheus/Grafana/NewRelic.",
        "brecha": "Ampliar exposure metrics con seguridad o documentar Render metrics + umbrales",
        "accion": "Con autorización: endpoint metrics acotado o export; capturas Render",
        "prio": "P0",
        "resp": "DevOps",
        "pts": 2,
    },
    {
        "criterio": "3 · Métricas + Plan",
        "max": 5,
        "req": "Métricas MyCar definidas/implementadas + plan (objetivo, frecuencia, responsable, umbrales, incidentes)",
        "estado": "NO CUMPLE — métricas no implementadas como producto; plan formal ausente",
        "evidencia": "Conceptos operativos existen (outbox estados, cron) pero no panel/métricas expuestas ni plan académico",
        "archivo": "— / docs operativos parciales FCM",
        "prueba": "No hay histórico de series de métricas en repo",
        "obs": "No inventar valores",
        "brecha": "PLAN_MONITOREO + implementación mínima de contadores/consulta",
        "accion": "Redactar plan ya; código solo con autorización",
        "prio": "P0",
        "resp": "Equipo + docente evidencias",
        "pts": 2,
    },
    # C4 — PRIORITARIO
    {
        "criterio": "4. Mantenimiento del proyecto",
        "max": 5,
        "req": "Cron jobs funcionales automatizados; backups programados; scripts; documentación procedimientos",
        "estado": "PARCIAL — crons SÍ; backups MANUALES con evidencia; falta programación de backup + doc unificada",
        "evidencia": "Worker LIVE evalModo=COMPLETO; crons UTC 10 5 * * *, 0 10 * * *, */8 * * * *; scripts neon_backup_full.ps1; dumps en %LOCALAPPDATA%\\MyCar\\neon-backups (p.ej. 20261122)",
        "archivo": "cloudflare/mycar-alertas-cron/wrangler.toml; scripts/neon_backup_full.ps1; scripts/*.ps1",
        "prueba": "GET workers.dev 200 JSON con cronTriggersEsperados; backups en disco (no schedule OS/Task Scheduler evidenciado)",
        "obs": "Clasificación backup: SCRIPT EXISTENTE + EJECUCIONES MANUALES VERIFICABLES. NO = BACKUP PROGRAMADO Y VERIFICADO.",
        "brecha": "Backup programado (Task Scheduler/GitHub Action/Neon PITR documentado) + restore test + MANUAL_MANTENIMIENTO",
        "accion": "P0 doc procedimientos; P0 backup schedule con autorización; evidencia restore aislado",
        "prio": "P0",
        "resp": "Ops/DBA académico",
        "pts": 2,
    },
    {
        "criterio": "4 · Cron jobs",
        "max": 5,
        "req": "Cron jobs funcionales y automatizados",
        "estado": "CUMPLE (configuración + worker LIVE)",
        "evidencia": "Eval 00:10 Lima; Push 05:00; Keepalive */8; secreto cron (no expuesto)",
        "archivo": "wrangler.toml; src/index.js; endpoints internos",
        "prueba": "Worker JSON 2026-11-29; no se invocó /run-push global ni se leyó secreto",
        "obs": "E2E recepción push KM periódico sigue pendiente — no contradice existencia del cron",
        "brecha": "Capturas Cloudflare Cron Triggers dashboard (humana)",
        "accion": "Lista de capturas en 04_/",
        "prio": "P1",
        "resp": "Ops",
        "pts": 2,
    },
    {
        "criterio": "4 · Backups programados",
        "max": 5,
        "req": "Backups programados correctamente + retención/recuperación",
        "estado": "NO CUMPLE estándar esperado (solo manual/script)",
        "evidencia": "neon_backup_full.ps1; meta stamps 20261120–20261122; docs PREP_FINAL_V26_BACKUP / DEPLOY gates",
        "archivo": "scripts/neon_backup_full.ps1; docs/PREP_FINAL_V26_BACKUP.md",
        "prueba": "Archivos .sql/.meta en neon-backups (conteo>0). Sin tarea programada evidenciada en auditoría.",
        "obs": "Neon puede ofrecer PITR según plan — no verificado ni documentado como evidencia del equipo en esta auditoría",
        "brecha": "Programación + retención + restore drill documentado",
        "accion": "Proponer schedule semanal + prueba restore en DB vacía local — REQUIERE AUTORIZACIÓN",
        "prio": "P0",
        "resp": "Ops",
        "pts": 2,
    },
    # C5
    {
        "criterio": "5. Construcción del producto final",
        "max": 4,
        "req": "1 Completitud 2 Coherencia docs 3 Buenas prácticas 4 Autoría/dominio",
        "estado": "PARCIAL ALTO — producto amplio; coherencia/release y algunas pruebas pendientes",
        "evidencia": "63 RF catálogo; APK 1.0.32 vc104 local; backend LIVE; ENTREGA_DOCUMENTACION_FINAL_MYCAR; arquitectura capas",
        "archivo": "android/; backend/; ENTREGA_DOCUMENTACION_FINAL_MYCAR/",
        "prueba": "No se re-ejecutó batería completa en esta auditoría; se citan evidencias previas",
        "obs": "RF44 Excel≡alias RF43 código; RF65 implementado vs catálogo histórico post-MVP; Inicio×3 en 1.0.31+; PR#60 no verificable (gh ausente)",
        "brecha": "Cerrar coherencia RF43/44/65 en exposición; matriz versiones APK vs Render tip; demo dominio",
        "accion": "Guion sustentación + matriz versiones actualizada; no features nuevas",
        "prio": "P1",
        "resp": "Equipo completo",
        "pts": 2.5,
    },
    {
        "criterio": "5 · Completitud alcance",
        "max": 4,
        "req": "Solución completa respecto al alcance comprometido (63 RF vigentes; no inventar)",
        "estado": "MAYORMENTE CUMPLE — RF44 E2E push pendiente; algunos EA PENDIENTE en matrices TIVE",
        "evidencia": "ESTADO_IMP docs entrega; EliminacionVehiculo; planes sandbox",
        "archivo": "01_MyCar_Requerimientos…; Controllers",
        "prueba": "Auditorías módulo previas",
        "obs": "Alcance: app Android + API + módulos listados en catálogo 63 RF; pagos reales fuera de alcance",
        "brecha": "Declarar explícitamente postergados/pendientes ante docente",
        "accion": "Hoja ALCANCE_COMPROMETIDO en 05_",
        "prio": "P1",
        "resp": "Analista/PM académico",
        "pts": 2.5,
    },
    # C6
    {
        "criterio": "6. Sustentación oral",
        "max": 2,
        "req": "Secuencia lógica, fluidez, coherencia, dominio sección, relación con curso",
        "estado": "NO EVALUABLE POR CÓDIGO — preparación documental PARCIAL",
        "evidencia": "Docs cierre, arquitectura, API, manuales; sin deck de diapositivas verificado en repo",
        "archivo": "ENTREGA_DOCUMENTACION_FINAL_MYCAR; docs/cierre",
        "prueba": "N/A presencial",
        "obs": "No asignar 2 automáticamente. Estimación condicionada.",
        "brecha": "Guion por expositor + ensayos + demos reales (health, cron, login MFA, IDOR demo)",
        "accion": "Usar 06_Sustentacion/GUION y lista de capturas; ensayar respuestas Maven/Actuator/Cron/Backup",
        "prio": "P0",
        "resp": "Todos los expositores",
        "pts": 1.0,  # condicionado: potencial si ensayan; no garantizado
    },
]


def gen_excel():
    path = OUT / "07_Matriz_y_Plan" / "MYCAR_AUDITORIA_RUBRICA_FINAL_20_PUNTOS.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "MATRIZ_RUBRICA"
    headers = [
        "Criterio", "Puntaje máximo", "Requisito estándar esperado", "Estado real",
        "Evidencia", "Archivo/código relacionado", "Prueba ejecutada", "Observación",
        "Brecha detectada", "Acción correctiva", "Prioridad", "Responsable sugerido",
        "Puntaje estimado sustentable",
    ]
    ws.append(headers)
    style_header(ws, 1, len(headers))
    for f in FILAS:
        ws.append([
            f["criterio"], f["max"], f["req"], f["estado"], f["evidencia"], f["archivo"],
            f["prueba"], f["obs"], f["brecha"], f["accion"], f["prio"], f["resp"], f["pts"],
        ])
        r = ws.max_row
        for c in range(1, 14):
            cell = ws.cell(r, c)
            cell.font = NF
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            cell.border = THIN
        pts = f["pts"]
        if pts >= f["max"] * 0.9:
            ws.cell(r, 13).fill = OK
        elif pts >= f["max"] * 0.4:
            ws.cell(r, 13).fill = WARN
        else:
            ws.cell(r, 13).fill = BAD
    ws.row_dimensions[1].height = 30
    autosize(ws)

    # RESUMEN — puntajes por criterio principal (no sumar filas detalle)
    resumen = wb.create_sheet("RESUMEN_20_PUNTOS", 0)
    resumen["A1"] = "MyCar — Resumen rúbrica 20 puntos"
    resumen["A2"] = f"Fecha auditoría: {FECHA}"
    resumen["A3"] = "Método: solo niveles oficiales de la rúbrica. Oral = estimación condicionada."
    resumen["A4"] = "Worktree: MyCar-hardening-1027 @ 925b424 (docs tip) + cambios locales APK 1.0.32 no necesariamente en ese commit tip docs"
    resumen["A5"] = "Backend LIVE verificado: https://mycar-backend-1dxi.onrender.com/actuator/health → UP"
    resumen.append([])
    resumen.append([
        "Criterio", "Máx", "Estimado sustentable", "Pendiente de demostrar",
        "Nivel rúbrica usado", "Veredicto breve",
    ])
    style_header(resumen, 7, 6)
    criterios = [
        ("1. Testing y seguridad", 2, 1.5, 0.5, "1.5", "Suites+seguridad reales; talleres % y reporte unificado incompletos"),
        ("2. Despliegue Java/Maven", 2, 1.5, 0.5, "1.5", "Deploy LIVE+Maven+Docker; expediente taller 80% incompleto"),
        ("3. Monitoreo", 5, 2.0, 3.0, "2", "Health+logs niveles+keepalive; falta estructurado/métricas/plan"),
        ("4. Mantenimiento", 5, 2.0, 3.0, "2", "Crons LIVE+scripts; backups NO programados"),
        ("5. Producto final", 4, 2.5, 1.5, "2.5", "Producto amplio; coherencia/release/E2E parcial"),
        ("6. Sustentación oral", 2, 1.0, 1.0, "1 (condicionado)", "No evaluable por repo; prep parcial"),
    ]
    total_max = 0
    total_est = 0.0
    total_pend = 0.0
    for row in criterios:
        resumen.append(list(row))
        total_max += row[1]
        total_est += row[2]
        total_pend += row[3]
        r = resumen.max_row
        for c in range(1, 7):
            resumen.cell(r, c).border = THIN
            resumen.cell(r, c).alignment = Alignment(wrap_text=True)
        if row[2] >= row[1] * 0.75:
            resumen.cell(r, 3).fill = OK
        elif row[2] >= row[1] * 0.35:
            resumen.cell(r, 3).fill = WARN
        else:
            resumen.cell(r, 3).fill = BAD
    resumen.append([])
    resumen.append(["Puntaje máximo", total_max])
    resumen.append(["Puntaje estimado actual (sustentable)", total_est])
    resumen.append(["Puntaje pendiente de demostrar / cerrar", total_pend])
    resumen.append(["Diferencia respecto a 20", round(20 - total_est, 1)])
    resumen.append([])
    resumen.append(["Principales brechas (bloquean 20/20)"])
    for b in [
        "Monitoreo: sin logs estructurados, sin métricas implementadas, sin plan formal → atrapa ~3 pts",
        "Mantenimiento: backups no programados + doc procedimientos incompleta → atrapa ~3 pts",
        "Testing/Seguridad: expediente talleres 60%/70% y reporte unificado → hasta 0.5 pts",
        "Despliegue: evidencias taller 80% + observaciones profesor → hasta 0.5 pts",
        "Producto: coherencia RF43/44/65 + release candidata vs validada + demos → hasta 1.5 pts",
        "Oral: depende 100% de exposición presencial (0–2)",
    ]:
        resumen.append([b])
    resumen.append([])
    resumen.append(["¿Se puede aspirar a 20/20 con el estado actual?"])
    resumen.append(["NO de forma inmediata. El estado actual sustenta ~10.5/20. 20/20 requiere cerrar P0 de Monitoreo+Mantenimiento+expedientes talleres+oral excelente."])
    resumen.append([])
    resumen.append(["Rango si cierran P0 documentales+técnicos autorizados y oral 2"])
    resumen.append(["Escenario realista post-P0: 17–19 / 20. Escenario 20/20 solo si el docente acepta evidencias de talleres/observaciones y monitoreo/mantenimiento al estándar."])
    autosize(resumen)

    # Hoja pruebas
    wp = wb.create_sheet("TABLA_PRUEBAS")
    wp.append(["Prueba", "Herramienta", "Objetivo", "Resultado", "Evidencia", "Estado"])
    style_header(wp, 1, 6)
    for row in [
        ("Unitarias backend", "JUnit 5 + Spring Boot Test", "Reglas/servicios", "Documentado PASS en cierre", "docs/cierre; src/test", "EJECUTADO (histórico)"),
        ("Integración API", "MockMvc", "HTTP controllers", "PASS en suites IT", "*IntegrationTest.java", "EJECUTADO"),
        ("Android unit", "JUnit (JVM)", "ViewModel/reglas UI", "Presentes 44 clases test", "android/.../test", "PRESENTE"),
        ("IDOR unitario", "JUnit IdorCruzadoUsuariosTest", "A≠B ownership", "11 PASS documentados", "VALIDACION_FINAL_1.0.29", "APROBADO unitario"),
        ("IDOR HTTP aislado", "scripts/idor_http_aislado.ps1", "HTTP cruzado", "No corrido sin JDBC test", "MATRIZ_PRUEBAS_1.0.29", "PENDIENTE"),
        ("E2E push KM periódico", "FCM + cron natural", "Recepción dispositivo", "Pendiente ciclo", "auditorías KM", "PENDIENTE"),
        ("Health producción", "HTTP GET actuator", "Disponibilidad", "200 UP (esta auditoría)", "mycar-backend-1dxi.onrender.com", "VERIFICADO"),
        ("Worker cron", "HTTP GET workers.dev", "Config crons", "200 JSON COMPLETO", "mycar-alertas-cron", "VERIFICADO config"),
        ("Backup Neon", "pg_dump vía script", "Respaldo", "Dumps manuales en disco", "neon-backups 20261122", "MANUAL OK"),
        ("Security SOAT", "Unit crypto + docs", "Cifrado/máscara", "Tests + ENTREGA_SOAT_SEGURIDAD_F1", "docs/", "DOCUMENTADO"),
    ]:
        wp.append(list(row))
        for c in range(1, 7):
            wp.cell(wp.max_row, c).border = THIN
            wp.cell(wp.max_row, c).alignment = Alignment(wrap_text=True)
    autosize(wp)

    # Crons
    wc = wb.create_sheet("CRONS")
    wc.append(["Nombre", "Expresión UTC", "Zona (equiv.)", "Acción", "Evidencia", "Estado"])
    style_header(wc, 1, 6)
    for row in [
        ("eval-alertas-km", "10 5 * * *", "America/Lima 00:10", "POST evaluar alertas + recordatorios KM", "wrangler.toml + worker JSON", "CONFIGURADO; ejecución diaria no capturada en esta auditoría"),
        ("despacho-push", "0 10 * * *", "America/Lima 05:00", "POST despachar outbox push", "wrangler + index.js", "CONFIGURADO"),
        ("keepalive", "*/8 * * * *", "UTC cada 8 min", "GET/POST keepalive health/wake", "wrangler + KeepAliveController", "CONFIGURADO"),
    ]:
        wc.append(list(row))
    autosize(wc)

    # Versiones
    wv = wb.create_sheet("MATRIZ_VERSIONES")
    wv.append(["Componente", "Valor", "Notas"])
    style_header(wv, 1, 3)
    for row in [
        ("Android local documentado", "1.0.32 / vc104", "Incluye fix atrás KM; SHA entregas locales"),
        ("Android tip git docs branch", "925b424 docs cierre 1.0.29", "No confundir tip docs con APK 1.0.32"),
        ("Backend LIVE URL", "mycar-backend-1dxi.onrender.com", "Health UP verificado"),
        ("Commit desplegado exacto", "NO determinado en esta auditoría", "Requiere captura Render / release commit — NO inventar"),
        ("PR #60 Inicio compacto", "NO verificable (gh CLI ausente)", "Funcionalidad en APK≥1.0.31 local"),
        ("Neon", "Usado por profile neon", "Backups manuales evidentes; PITR no auditado"),
        ("Supabase", "Docs + código storage privado", "Dashboard no capturado aquí"),
        ("Firebase FCM", "firebase-admin + Android", "E2E KM push pendiente"),
        ("Cloudflare", "mycar-alertas-cron COMPLETO", "Worker LIVE 200"),
    ]:
        wv.append(list(row))
    autosize(wv)

    wb.save(path)
    return path, total_est


def gen_plan_word():
    path = OUT / "07_Matriz_y_Plan" / "MYCAR_PLAN_DE_MEJORA_PARA_20.docx"
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Arial"
    style.font.size = Pt(11)
    cover(doc, "Plan de mejora para aspirar a 20/20")
    doc.add_heading("1. Veredicto ejecutivo", level=1)
    p = doc.add_paragraph()
    set_run(
        p.add_run(
            "Con el estado actual NO se puede afirmar 20/20. Puntaje estimado sustentable ≈ 10.5/20 "
            "(oral condicionado en 1.0). Los 10 puntos de Monitoreo+Mantenimiento concentran ~6 puntos de brecha. "
            "No se implementó código en esta auditoría."
        )
    )

    doc.add_heading("2. Acciones P0 — necesarias para el estándar esperado", level=1)
    acciones_p0 = [
        (
            "Plan de monitoreo académico",
            "3 Monitoreo",
            "No existe plan formal con umbrales/responsable/escalamiento",
            "PLAN_MONITOREO_MYCAR.docx con métricas (health, errores, outbox, cron, FCM), frecuencia, dueño, acciones",
            "Nuevo doc en 03_Monitoreo/",
            "Revisión docente / checklist",
            "Bajo",
            "No código",
            "No deploy",
            "Sí capturas Render health + worker",
        ),
        (
            "Logs estructurados (propuesta→OK)",
            "3 Monitoreo",
            "Solo SLF4J texto",
            "JSON/campos normalizados sin PII/secretos",
            "logback-spring.xml / encoder",
            "Muestra de log en Render",
            "Medio (ruido logs)",
            "Sí código",
            "Sí deploy tras OK",
            "Captura log sample",
        ),
        (
            "Métricas mínimas",
            "3 Monitoreo",
            "Sin micrometer/panel",
            "Contadores outbox PENDIENTE/ERROR/ENVIADO + health; o metrics Actuator acotado",
            "pom + config + posiblemente endpoint admin",
            "Consulta métrica / captura",
            "Medio",
            "Sí código",
            "Sí deploy",
            "Capturas",
        ),
        (
            "Backups programados",
            "4 Mantenimiento",
            "Solo script manual",
            "Tarea semanal + retención + meta",
            "Task Scheduler / automatización autorizada + neon_backup_full.ps1",
            "Stamp nuevo + log tarea",
            "Medio (credenciales)",
            "Script/ops",
            "No app deploy",
            "Sí evidencia humana",
        ),
        (
            "Restore drill documentado",
            "4 Mantenimiento",
            "Restore citado pero no expediente reciente",
            "Restaurar dump en Postgres vacío local y checklist PASS",
            "docs + DB local",
            "Acta restore",
            "Medio",
            "Ops",
            "No prod write",
            "Sí",
        ),
        (
            "Manual de mantenimiento unificado",
            "4 Mantenimiento",
            "Procedimientos dispersos",
            "Frecuencias, responsables, fallos, cron, backup, rollback",
            "04_Mantenimiento_Cron_Backups/",
            "Lectura + demo",
            "Bajo",
            "No código",
            "No",
            "Capturas cron dashboard",
        ),
        (
            "Expediente Taller Testing 60% + Seguridad 70%",
            "1 Testing/Seguridad",
            "Sin % histórico empaquetado",
            "Informe con base de cálculo, fechas, observaciones cerradas, reporte seguridad",
            "01_Testing_y_Seguridad/",
            "Aceptación docente",
            "Bajo",
            "No",
            "No",
            "Sí (corridas, pantallas)",
        ),
        (
            "Expediente Taller Despliegue 80%",
            "2 Despliegue",
            "Deploy real sí; bitácora taller incompleta",
            "Guía Maven/Docker/Render + observaciones levantadas",
            "02_Despliegue_Java_Maven/",
            "Demo health",
            "Bajo",
            "No",
            "No",
            "Sí Render dashboard",
        ),
        (
            "Preparación oral ensayada",
            "6 Oral",
            "Sin garantía presencial",
            "Cada expositor domina su bloque con demo",
            "06_Sustentacion/",
            "Simulacro",
            "Bajo",
            "No",
            "No",
            "Demos en vivo",
        ),
    ]
    for i, a in enumerate(acciones_p0, 1):
        doc.add_heading(f"P0.{i} {a[0]}", level=2)
        labels = [
            "Problema", "Criterio", "Evidencia actual", "Resultado esperado", "Archivos",
            "Verificación", "Riesgo regresión", "¿Código?", "¿Deploy?", "¿Capturas/humano?",
        ]
        for lab, val in zip(labels, a[1:]):
            para = doc.add_paragraph()
            set_run(para.add_run(f"{lab}: "), 11, True)
            set_run(para.add_run(val), 11)

    doc.add_heading("3. Acciones P1 — importantes para sustentación", level=1)
    for t in [
        "Capturas Cloudflare Cron Triggers y Worker metrics/logs (sin secretos).",
        "Matriz versiones APK 1.0.30/31/32 vs commit Render exacto (obtener de dashboard).",
        "Guion demo: login, MFA admin, IDOR fallo esperado, health, worker JSON, backup meta file.",
        "Aclarar RF43 código vs RF44 Excel en 30 segundos.",
        "Declarar pendientes honestos: E2E push KM, IDOR HTTP live.",
        "Exportar reportes surefire/gradle a evidencia.",
    ]:
        doc.add_paragraph(t, style="List Bullet")

    doc.add_heading("4. Acciones P2 — opcionales", level=1)
    for t in [
        "APM de pago (Datadog/New Relic) — no necesario si métricas+plan bastan.",
        "Nuevas features fuera de rúbrica.",
        "GitHub Release pública — solo si el curso lo pide explícitamente.",
    ]:
        doc.add_paragraph(t, style="List Bullet")

    doc.add_heading("5. Qué NO hacer ahora", level=1)
    for t in [
        "No implementar código de monitoreo/backups hasta autorización explícita.",
        "No exponer MYCAR_CRON_SECRET ni claves.",
        "No ejecutar /run-push global ni migraciones Neon.",
        "No inventar capturas ni porcentajes de talleres.",
    ]:
        doc.add_paragraph(t, style="List Bullet")

    doc.add_heading("6. Respuestas directas", level=1)
    doc.add_paragraph(
        "¿Podemos aspirar a 20/20 con el estado actual? "
        "Aspirar sí como meta; afirmarlo hoy no. Hoy ~10.5/20 sustentables."
    )
    doc.add_paragraph(
        "¿Qué impide el estándar esperado? "
        "Principalmente Monitoreo (logs estructurados, métricas, plan) y Mantenimiento "
        "(backups programados + procedimientos), más expedientes de talleres y la oral."
    )
    doc.add_paragraph(
        "¿Qué hacer exactamente? "
        "Ejecutar P0 documentales inmediatamente; solicitar autorización para P0 técnicos "
        "(logging JSON, metrics, schedule backup); ensayar sustentación con demos LIVE."
    )
    doc.save(path)
    return path


def write_side_docs():
    # Informe diagnóstico markdown corto en raíz
    (OUT / "00_DIAGNOSTICO_RUBRICA_20.md").write_text(
        f"""# Diagnóstico rúbrica MyCar — {FECHA}

## Veredicto
**Puntaje estimado sustentable: 10.5 / 20** (oral condicionado en 1.0).  
**¿20/20 hoy?** No.  
**Prioridad:** cerrar Monitoreo (5) y Mantenimiento (5).

## Tabla rápida
| Criterio | Máx | Estimado | Notas |
|---|---:|---:|---|
| 1 Testing y seguridad | 2 | 1.5 | Suites reales; talleres % / reporte unificado incompletos |
| 2 Despliegue | 2 | 1.5 | LIVE UP + Maven/Docker; expediente taller 80% incompleto |
| 3 Monitoreo | 5 | 2 | Health+logs; sin estructurado/métricas/plan |
| 4 Mantenimiento | 5 | 2 | Crons LIVE; backups manuales ≠ programados |
| 5 Producto final | 4 | 2.5 | Amplio; coherencia/release/E2E parcial |
| 6 Oral | 2 | 1* | *condicionado a exposición |
| **Total** | **20** | **10.5** | |

## LIVE verificado en auditoría (solo lectura)
- `GET https://mycar-backend-1dxi.onrender.com/actuator/health` → UP
- `GET https://mycar-alertas-cron.mycargrupo1.workers.dev/` → COMPLETO + 3 crons

## No hecho en esta auditoría
Código, APK, deploy, cambios Neon/cron/secretos, merge PR.
""",
        encoding="utf-8",
    )

    (OUT / "01_Testing_y_Seguridad" / "README_EVIDENCIAS.md").write_text(
        """# 01 — Testing y Seguridad

## Evidencias existentes (referencias)
- `docs/cierre/VALIDACION_FINAL_1.0.29.md` — IDOR unitario, suite 108
- `docs/cierre/MATRIZ_PRUEBAS_1.0.29.md`
- `docs/cierre/INFORME_PREDEPLOY_1.0.29.md`
- `docs/ENTREGA_SOAT_SEGURIDAD_F1.md`
- `backend/src/test/java/**` (~118)
- `android/app/src/test/java/**` (~44)
- `scripts/idor_http_aislado.ps1` (procedimiento; ejecución HTTP PENDIENTE)

## Pendiente de generar (humano)
| Evidencia | Dónde | Qué mostrar | Criterio |
|---|---|---|---|
| Corrida Maven surefire | PC dev | Resumen tests PASS | C1 |
| Corrida Gradle test | PC dev | Android unit PASS | C1 |
| Informe taller Testing 60% | Curso/Drive | % con base definida + fecha | C1 |
| Informe taller Seguridad 70% | Curso/Drive | Observaciones levantadas/cerradas | C1 |
| Captura MFA admin | App | Challenge TOTP | C1 |
| Captura IDOR denegado | App/HTTP | 403 vehículo ajeno | C1 |

## Herramientas atribuidas (solo presentes)
JUnit, Spring Boot Test, MockMvc, H2, scripts PowerShell, ADB (ops). No afirmar herramientas no instaladas.
""",
        encoding="utf-8",
    )

    (OUT / "02_Despliegue_Java_Maven" / "README_EVIDENCIAS.md").write_text(
        """# 02 — Despliegue Java / Maven

## Hechos verificados
- `backend/pom.xml` — Java 21, spring-boot-maven-plugin, actuator
- `Dockerfile` raíz — `mvn -B -Dmaven.test.skip=true package` → JRE 21
- Profiles `neon,render`
- Health LIVE UP (auditoría)

## Procedimiento build (referencia)
```
cd backend
./mvnw -B -DskipTests package
# o imagen:
docker build -t mycar-backend .
```

## Capturas pendientes (humanas)
| Pantalla | Lugar | Mostrar | Criterio |
|---|---|---|---|
| Render service | Dashboard Render | Service live + last deploy | C2 |
| Env vars (nombres) | Render | Lista nombres sin valores | C2 |
| Logs deploy | Render | Arranque Spring sin secretos | C2 |
| Taller 80% | Material curso | Avance/observaciones | C2 |
""",
        encoding="utf-8",
    )

    (OUT / "03_Monitoreo" / "README_EVIDENCIAS.md").write_text(
        """# 03 — Monitoreo (brecha prioritaria · 5 pts)

## Estado real
| Elemento | Estado |
|---|---|
| SLF4J niveles INFO/WARN/ERROR | Sí en código |
| Logs estructurados (JSON/MDC) | No |
| Actuator health | Configurado + LIVE UP |
| Liveness/Readiness | Sí (render props) |
| Metrics/Prometheus | No en pom/exposure |
| Plan monitoreo formal | Ausente |
| APM externo | No |

## Distinción herramienta
- **INSTALADA:** spring-boot-starter-actuator
- **CONFIGURADA:** solo `health` (+ probes)
- **FUNCIONANDO:** health UP verificado

## Capturas pendientes
| Pantalla | Qué mostrar |
|---|---|
| Browser health | `{"status":"UP",...}` |
| Render metrics (si hay) | CPU/memoria del free tier |
| Log sample | Línea INFO cron/push sin secretos |

## Propuesta (requiere autorización para código)
1. Documentar PLAN_MONITOREO (sin código).
2. Logback JSON encoder.
3. Micrometer + metrics limitadas o consulta admin de outbox counts.
""",
        encoding="utf-8",
    )

    (OUT / "03_Monitoreo" / "BORRADOR_PLAN_MONITOREO.md").write_text(
        """# Borrador — Plan de monitoreo MyCar (completar con responsables del equipo)

## Objetivo
Detectar indisponibilidad del API, fallos de cron/push y degradación de outbox antes de impacto a usuarios académicos.

## Métricas clave propuestas
| Métrica | Fuente | Umbral sugerido | Acción |
|---|---|---|---|
| Health status | `/actuator/health` | ≠ UP > 5 min | Revisar Render + keepalive |
| Cold starts / timeouts cron | Logs Worker + Render | >3 fallos wake/día | Ajustar keepalive / horarios |
| Outbox PENDIENTE/ERROR | DB/consulta interna | ERROR creciente | Revisar FCM creds/tokens |
| HTTP 5xx | Render logs | picos anómalos | Rollback candidato |
| DB connectivity | Errores JPA en logs | errores sostenidos | Revisar Neon |

## Herramientas
Actuator health (actual); logs Render; Cloudflare Worker status; (futuro) metrics estructuradas.

## Frecuencia
- Diaria: health + worker JSON
- Semanal: revisión outbox/errores
- Pre-deploy: health + smoke auth

## Responsable
_Definir nombres del equipo_

## Escalamiento
1. Dev de guardia → 2. Lead → 3. Docente solo si afecta entrega

## Recuperación
Keepalive, restart Render, rollback imagen, reintento despacho (sin flood).

## Evidencia
Adjuntar capturas datadas en esta carpeta (no fabricar).
""",
        encoding="utf-8",
    )

    (OUT / "04_Mantenimiento_Cron_Backups" / "README_EVIDENCIAS.md").write_text(
        """# 04 — Mantenimiento · Cron · Backups

## Crons (evidencia LIVE 2026-11-29)
| Cron UTC | Lima | Acción |
|---|---|---|
| 10 5 * * * | 00:10 | Eval alertas + KM |
| 0 10 * * * | 05:00 | Despacho push |
| */8 * * * * | cada 8 min | Keepalive |

Worker: `mycar-alertas-cron` · EVAL_MODO vars COMPLETO

## Backups — clasificación honesta
| Tipo | ¿MyCar? |
|---|---|
| BACKUP MANUAL | Sí (pre-migrate gates) |
| SCRIPT DE BACKUP EXISTENTE | Sí `scripts/neon_backup_full.ps1` |
| BACKUP PROGRAMADO | **No evidenciado** |
| BACKUP PROGRAMADO Y VERIFICADO | **No** |

Dumps locales observados: stamps 20261120, 20261121, 20261122 bajo `%LOCALAPPDATA%\\MyCar\\neon-backups\\`.

## Capturas pendientes
- Cloudflare → Triggers
- Explorador con `.meta.txt` de backup (sin abrir SQL con PII en pantalla compartida)
- Acta de restore en DB local vacía
""",
        encoding="utf-8",
    )

    (OUT / "05_Producto_Final" / "ALCANCE_Y_COHERENCIA.md").write_text(
        """# 05 — Producto final · Alcance y coherencia

## Alcance comprometido (académico)
App Android `com.mycar.app` + API Spring Boot + PostgreSQL/Neon + storage privado + FCM + crons:
cuenta, vehículos, KM, mantenimientos, alertas, SOAT, licencia, TIVE, talleres, fotos/docs, PDF, planes Free/Premium sandbox (sin pago real), notificaciones, admin MFA.

## 63 RF
Catálogo vigente RF01–RF66 sin RF26/49/57. No renumerar.

## Equivalencias críticas
- **RF44 Excel** = recordatorios KM periódicos = alias código **RF43** (V37)
- **RF43 Excel** = actualizar imagen vehículo
- **RF62** = catálogo tipos mantenimiento
- **RF65** = eliminación vehículo (código presente; catálogo histórico decía post-MVP)

## Versionado
- APK local reciente: 1.0.32 vc104 (fix atrás KM)
- No afirmar Release GitHub publicada ni E2E push KM PASS
- PR#60: funcionalidad Inicio×3 en APK≥1.0.31; merge remoto no verificado aquí
""",
        encoding="utf-8",
    )

    (OUT / "06_Sustentacion" / "GUION_Y_PREGUNTAS.md").write_text(
        """# 06 — Sustentación oral (preparación · no garantiza nota)

## Secuencia sugerida (12–15 min + demos)
1. Problema y alcance (1 min)
2. Arquitectura Android↔API↔Neon↔Supabase↔FCM↔Cloudflare (2)
3. Testing + seguridad (IDOR/OTP/MFA) (2)
4. Despliegue Maven/Docker/Render + health LIVE (2)
5. Monitoreo: honestidad (health ahora; plan/métricas en mejora) (1.5)
6. Mantenimiento: crons LIVE + backups script/manual → roadmap programado (1.5)
7. Demo app (login, vehículo, alerta/notif) (3)
8. Conclusiones y pendientes honestos (1)

## Demos obligatorias
- Health UP en navegador
- Worker JSON crons
- App: flujo KM o alerta
- Admin MFA (si expositor admin)
- Mostrar test IDOR en IDE (nombre clase + assert)

## Preguntas probables → anclas de respuesta
| Pregunta | Ancla en proyecto |
|---|---|
| ¿Maven? | `pom.xml` + etapa build Dockerfile `mvn package` |
| ¿Docker? | Multi-stage temurin 21; user no root 10001 |
| ¿Render? | Profile render; PORT; health probes |
| ¿Logs estructurados? | Hoy SLF4J; plan JSON (no fingir que ya hay) |
| ¿Métricas? | Health sí; metrics endpoint no expuesto |
| ¿Cron? | Cloudflare 00:10 / 05:00 / */8 |
| ¿Backup? | Script pg_dump; aún no Task Scheduler |
| ¿OTP/MFA? | Verification + MfaController TOTP |
| ¿IDOR? | IdorCruzadoUsuariosTest + ownership services |
| ¿FCM? | Outbox + worker despacho; E2E KM periódico pendiente |

## Nota
La calificación oral la asigna el docente en acto. Este guion solo prepara.
""",
        encoding="utf-8",
    )

    (OUT / "07_Matriz_y_Plan" / "LISTA_CAPTURAS_PENDIENTES.md").write_text(
        """# Lista de capturas a generar (NO fabricar)

| # | Pantalla | Dónde | Debe mostrar | Criterio |
|---|---|---|---|---|
| 1 | Health browser | URL actuator | status UP | C2/C3 |
| 2 | Render overview | Dashboard | servicio live | C2 |
| 3 | Render logs | Dashboard | arranque sin secretos | C2/C3 |
| 4 | Cloudflare triggers | Dashboard | 3 crons | C4 |
| 5 | Worker JSON | workers.dev | COMPLETO + paths | C4 |
| 6 | Surefire resumen | PC | tests PASS | C1 |
| 7 | Gradle test | PC | Android PASS | C1 |
| 8 | MFA | App admin | prompt TOTP | C1 |
| 9 | Backup meta | LOCALAPPDATA | stamp+bytes | C4 |
| 10 | App Inicio/KM | Samsung | flujo real | C5/C6 |
""",
        encoding="utf-8",
    )


def main():
    write_side_docs()
    xlsx, total = gen_excel()
    plan = gen_plan_word()
    print("XLSX", xlsx)
    print("PLAN", plan)
    print("TOTAL_EST", total)
    print("OUT", OUT)


if __name__ == "__main__":
    main()
