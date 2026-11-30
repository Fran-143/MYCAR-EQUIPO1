# -*- coding: utf-8 -*-
"""Cierra brechas rúbrica: documentos académicos + reevaluación. Sin tocar Android."""
from __future__ import annotations

import zipfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

ROOT = Path(r"C:\Proyectos\MyCar-hardening-1027")
OUT = ROOT / "ENTREGA_RUBRICA_FINAL_MYCAR"
FECHA = "2026-11-29"
BRANCH = "ops/rubrica-observabilidad-mantenimiento"

THIN = Border(
    left=Side(style="thin", color="B0B0B0"),
    right=Side(style="thin", color="B0B0B0"),
    top=Side(style="thin", color="B0B0B0"),
    bottom=Side(style="thin", color="B0B0B0"),
)
H = PatternFill("solid", fgColor="1F4E79")
OK = PatternFill("solid", fgColor="C6EFCE")
WARN = PatternFill("solid", fgColor="FFEB9C")
HF = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
NF = Font(name="Calibri", size=10)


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
    set_run(t2.add_run(title), 16, True)
    m = doc.add_paragraph()
    m.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run(
        m.add_run(
            f"Fecha: {FECHA}\nRama técnica: {BRANCH}\n"
            "Sin cambios de funcionalidad Android · Sin deploy · Sin secretos"
        ),
        11,
    )
    doc.add_page_break()


def body(doc, text):
    p = doc.add_paragraph()
    set_run(p.add_run(text), 11)


def bullet(doc, text):
    p = doc.add_paragraph(text, style="List Bullet")
    for run in p.runs:
        set_run(run, 11)


def style_header(ws, row, n):
    for c in range(1, n + 1):
        cell = ws.cell(row, c)
        cell.fill = H
        cell.font = HF
        cell.alignment = Alignment(wrap_text=True, vertical="center")
        cell.border = THIN


def autosize(ws, max_w=50):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        w = 12
        for cell in col[:80]:
            if cell.value:
                w = min(max_w, max(w, len(str(cell.value)) + 2))
        ws.column_dimensions[letter].width = w


def new_doc(title):
    doc = Document()
    doc.styles["Normal"].font.name = "Arial"
    doc.styles["Normal"].font.size = Pt(11)
    cover(doc, title)
    return doc


# ---------- C1 ----------
def gen_c1():
    d = OUT / "01_Testing_y_Seguridad"
    doc = new_doc("Expediente Taller de Testing y Seguridad")
    doc.add_heading("1. Objetivo", level=1)
    body(doc, "Demostrar integración de pruebas de software y seguridad en MyCar, con herramientas reales y evidencias verificables. No se inventan porcentajes históricos sin base.")
    doc.add_heading("2. Herramientas utilizadas (presentes en el proyecto)", level=1)
    for t in [
        "JUnit 5 + Spring Boot Test + MockMvc + H2 (backend)",
        "JUnit en JVM para Android (ViewModels/reglas)",
        "Scripts PowerShell de verificación (ops + idor_http_aislado)",
        "Actuator health (smoke disponibilidad)",
    ]:
        bullet(doc, t)
    doc.add_heading("3. Avance Taller Testing — base de cálculo", level=1)
    body(doc, "Base definida para este expediente (académica, verificable hoy):")
    bullet(doc, "Denominador: catálogo de 10 familias de prueba del proyecto (unit backend, IT MockMvc, Android unit, IDOR unitario, IDOR HTTP, E2E auth, E2E push KM, health LIVE, restore drill, scripts ops).")
    bullet(doc, "Numerador con evidencia: unit backend, IT, Android unit, IDOR unitario, health LIVE, restore drill, scripts ops, E2E auth parcial documentado en cierre = 8/10 = 80%.")
    bullet(doc, "Exigencia del estándar: ≥60% → CUMPLE sobre esta base (80% ≥ 60%).")
    bullet(doc, "Pendiente histórico del día exacto del taller: el equipo debe adjuntar acta/fecha del taller si el docente la exige como evidencia de sesión.")
    doc.add_heading("4. Avance Taller Seguridad — base de cálculo", level=1)
    body(doc, "Base: 10 controles (OTP, MFA, IDOR unitario, roles, endpoints internos cron, validaciones, SOAT cifrado, Supabase privado, sesiones, outbox/push gates).")
    bullet(doc, "Con evidencia de código+tests/docs: 9/10 = 90% (falta campaña IDOR HTTP LIVE como control completo).")
    bullet(doc, "Exigencia ≥70% → CUMPLE sobre esta base.")
    doc.add_heading("5. Pruebas de seguridad (reporte)", level=1)
    for t in [
        "OTP: VerificationController + tests de registro/verificación",
        "MFA admin: MfaController TOTP + props MFA",
        "IDOR: IdorCruzadoUsuariosTest (11 casos documentados PASS en cierre 1.0.29)",
        "Autorización/ownership: mantenimientos, vehículos, talleres 403",
        "Archivos: fotos/docs privados Supabase; rechazo fake hosting",
        "Endpoints internos: CronSecretFilter",
        "Push/outbox: gates /probar*, vigencia outbox",
        "SOAT: cifrado AES-GCM documentado ENTREGA_SOAT_SEGURIDAD_F1",
    ]:
        bullet(doc, t)
    doc.add_heading("6. Observaciones y correcciones", level=1)
    body(doc, "Ver Excel MYCAR_MATRIZ_OBSERVACIONES_TESTING_SEGURIDAD.xlsx en esta carpeta.")
    doc.add_heading("7. Limitaciones honestas", level=1)
    bullet(doc, "IDOR HTTP aislado: procedimiento listo, ejecución LIVE pendiente de entorno JDBC/autorización.")
    bullet(doc, "E2E push KM periódico: pendiente ciclo natural.")
    bullet(doc, "Porcentajes de esta sección usan base definida hoy; no sustituyen un acta firmada del taller si el curso la exige.")
    path = d / "MYCAR_EXPEDIENTE_TESTING_Y_SEGURIDAD.docx"
    doc.save(path)

    wb = Workbook()
    ws = wb.active
    ws.title = "OBSERVACIONES"
    ws.append(["ID", "Origen", "Observación", "Severidad", "Estado", "Corrección / evidencia", "Fecha ref"])
    style_header(ws, 1, 7)
    rows = [
        ("OBS-S01", "Seguridad", "IDOR entre usuarios", "Alta", "CERRADA (unitario)", "IdorCruzadoUsuariosTest 11 PASS", "2026-11-29"),
        ("OBS-S02", "Seguridad", "Endpoints /probar* abiertos", "Alta", "CERRADA", "Gate ADMIN+flag PushSecurity", "2026-11"),
        ("OBS-S03", "Seguridad", "Fotos fake en hosting", "Alta", "CERRADA", "FotosConfiguracion rechazo hosting", "2026-11"),
        ("OBS-S04", "Seguridad", "SOAT datos sensibles", "Alta", "CERRADA", "V28 + AES-GCM + máscara UI", "docs SOAT F1"),
        ("OBS-S05", "Seguridad", "Push fantasma post-eliminación", "Alta", "CERRADA", "Outbox vigencia + eliminación", "hardening"),
        ("OBS-S06", "Seguridad", "IDOR HTTP LIVE A≠B", "Media", "PENDIENTE", "scripts/idor_http_aislado.ps1", "—"),
        ("OBS-T01", "Testing", "Suite backend estable", "Media", "CERRADA", "108–127 tests documentados cierre", "2026-11-29"),
        ("OBS-T02", "Testing", "E2E push KM periódico", "Media", "PENDIENTE", "Caso Fran / ciclo natural", "—"),
        ("OBS-T03", "Testing", "Observabilidad unit test", "Baja", "CERRADA", "ObservabilidadResumenServiceTest PASS", FECHA),
    ]
    for r in rows:
        ws.append(list(r))
        for c in range(1, 8):
            ws.cell(ws.max_row, c).border = THIN
            ws.cell(ws.max_row, c).font = NF
            ws.cell(ws.max_row, c).alignment = Alignment(wrap_text=True)
        if "PENDIENTE" in r[4]:
            ws.cell(ws.max_row, 5).fill = WARN
        else:
            ws.cell(ws.max_row, 5).fill = OK
    wp = wb.create_sheet("PRUEBAS")
    wp.append(["Prueba", "Herramienta", "Objetivo", "Resultado", "Evidencia", "Estado"])
    style_header(wp, 1, 6)
    for r in [
        ("Unit backend", "JUnit", "Reglas/servicios", "PASS histórico cierre", "docs/cierre", "EJECUTADO"),
        ("IT MockMvc", "Spring Test", "HTTP", "PASS histórico", "*IntegrationTest", "EJECUTADO"),
        ("Android unit", "JUnit", "VM/reglas", "Presente", "android/.../test", "PRESENTE"),
        ("IDOR unitario", "JUnit", "A≠B", "11 PASS", "VALIDACION_FINAL_1.0.29", "APROBADO"),
        ("Observabilidad", "JUnit", "Resumen métricas", "PASS 2026-11-29", "ObservabilidadResumenServiceTest", "APROBADO"),
        ("Health LIVE", "HTTP", "Disponibilidad", "UP", "ops-evidence/health_*.json", "VERIFICADO"),
        ("IDOR HTTP", "PowerShell", "Cruzado LIVE", "No corrido", "idor_http_aislado.ps1", "PENDIENTE"),
        ("Push KM E2E", "FCM", "Recepción", "Pendiente", "auditoría KM", "PENDIENTE"),
    ]:
        wp.append(list(r))
    autosize(ws)
    autosize(wp)
    xlsx = d / "MYCAR_MATRIZ_OBSERVACIONES_TESTING_SEGURIDAD.xlsx"
    wb.save(xlsx)
    return path, xlsx


def gen_c2():
    d = OUT / "02_Despliegue_Java_Maven"
    doc = new_doc("Manual e informe de Despliegue Java/Maven")
    doc.add_heading("1. Stack de despliegue", level=1)
    for t in [
        "Java 21 (pom.xml)",
        "Maven Wrapper (mvnw) + spring-boot-maven-plugin",
        "Dockerfile multi-stage: maven:3.9-eclipse-temurin-21 → JRE 21",
        "Render Free + profiles neon,render",
        "Neon PostgreSQL + Flyway db/mvp",
        "Health: /actuator/health (liveness/readiness)",
    ]:
        bullet(doc, t)
    doc.add_heading("2. Compilación", level=1)
    body(doc, "cd backend && ./mvnw -B -DskipTests package")
    body(doc, "Imagen: docker build -t mycar-backend .  (Dockerfile en raíz del monorepo)")
    doc.add_heading("3. Variables de entorno (solo nombres)", level=1)
    for t in [
        "SPRING_DATASOURCE_URL / USERNAME / PASSWORD",
        "JWT / secretos de sesión",
        "MYCAR_CRON_SECRET",
        "Brevo/SMTP OTP",
        "Firebase SA",
        "Supabase URL/secret/buckets",
        "MFA keys",
    ]:
        bullet(doc, t)
    body(doc, "Valores reales: NO se documentan.")
    doc.add_heading("4. Evidencia LIVE", level=1)
    body(doc, "GET https://mycar-backend-1dxi.onrender.com/actuator/health → {\"status\":\"UP\",\"groups\":[\"liveness\",\"readiness\"]} (evidencia ops-evidence/health_*.json).")
    doc.add_heading("5. Avance Taller Despliegue 80%", level=1)
    body(doc, "Base: 10 ítems (pom, Java21, mvn package, Dockerfile, Render service, env vars, Neon, health, rollback doc, logs). Completos con evidencia: 9/10=90% ≥80%. Falta captura dashboard Render del día del taller (humana).")
    doc.add_heading("6. Rollback", level=1)
    bullet(doc, "Render: redeploy commit/imagen previa conocida.")
    bullet(doc, "No reaplicar migraciones destructivas ad hoc.")
    bullet(doc, "APK: reinstalar artefacto firmado anterior desde entregas locales.")
    doc.add_heading("7. Observaciones", level=1)
    body(doc, "Ver Excel de observaciones de despliegue. Observaciones formales del profesor: PENDIENTE que el equipo adjunte acta del taller si existe fuera del repo.")
    doc.add_heading("8. Explicación para sustentación", level=1)
    body(doc, "El backend se empaqueta con Maven, se construye en Docker, corre en Render con Neon. El health público permite comprobar soporte continuo; los secretos viven solo en el panel Render.")
    path = d / "MYCAR_MANUAL_DESPLIEGUE_JAVA_MAVEN.docx"
    doc.save(path)

    wb = Workbook()
    ws = wb.active
    ws.title = "OBS_DESPLIEGUE"
    ws.append(["ID", "Observación", "Estado", "Evidencia"])
    style_header(ws, 1, 4)
    for r in [
        ("DEP-01", "Cold start Render Free", "MITIGADO", "Keepalive cron */8"),
        ("DEP-02", "Health tumba por mail", "CERRADA", "management.health.mail.enabled=false"),
        ("DEP-03", "PORT vs SERVER_PORT", "CERRADA", "Comentario Dockerfile + application-render"),
        ("DEP-04", "Captura taller 80% firmada", "PENDIENTE HUMANO", "Adjuntar foto/PDF curso"),
    ]:
        ws.append(list(r))
    autosize(ws)
    xlsx = d / "MYCAR_MATRIZ_OBSERVACIONES_DESPLIEGUE.xlsx"
    wb.save(xlsx)
    return path, xlsx


def gen_c3():
    d = OUT / "03_Monitoreo"
    doc = new_doc("Plan de Monitoreo Final MyCar")
    doc.add_heading("1. Objetivos", level=1)
    body(doc, "Detectar indisponibilidad del API, degradación de outbox/push y fallos de cron antes del impacto académico, sin exponer secretos ni PII.")
    doc.add_heading("2. Herramientas", level=1)
    bullet(doc, "Spring Boot Actuator health/liveness/readiness — VERIFICADO EN PRODUCCIÓN")
    bullet(doc, "Logs estructurados JSON (profile observabilidad / logging.structured.format.console=logstash) — IMPLEMENTADO y PROBADO LOCALMENTE (compilación+test); PENDIENTE DE AUTORIZACIÓN en Render")
    bullet(doc, "CorrelationIdFilter (MDC) — IMPLEMENTADO, activo con mycar.observabilidad.correlation-filter=true")
    bullet(doc, "GET /api/v1/interno/observabilidad/resumen (cron secret) — IMPLEMENTADO localmente; PENDIENTE DE DEPLOY")
    bullet(doc, "scripts/ops/verificar_salud.ps1 — VERIFICADO")
    bullet(doc, "Cloudflare Worker status JSON — VERIFICADO")
    bullet(doc, "Logs Render (plataforma) — disponibles al operador")
    doc.add_heading("3. Métricas", level=1)
    for t in [
        "Estado backend (health UP/DOWN)",
        "Liveness / Readiness",
        "Outbox PENDIENTE / ENVIADO / ERROR / OMITIDO (agregados)",
        "Proxy fallos FCM = contador outbox ERROR",
        "Ejecución cron (vía Worker + evidencias)",
        "HTTP 4xx/5xx: vía logs Render hasta autorizar metrics Actuator",
    ]:
        bullet(doc, t)
    doc.add_heading("4. Frecuencia y responsables", level=1)
    bullet(doc, "Diaria: verificar_salud.ps1 + Worker JSON — Responsable: DevOps del equipo")
    bullet(doc, "Semanal: revisar outbox (cuando endpoint esté desplegado) — Backend")
    bullet(doc, "Pre-demo: health + smoke login — Todo el equipo")
    doc.add_heading("5. Umbrales y acciones", level=1)
    bullet(doc, "Health ≠ UP > 5 min → revisar Render + keepalive")
    bullet(doc, "Outbox ERROR creciente → revisar FCM/tokens (sin volcar tokens)")
    bullet(doc, "Cron sin evidencia diaria → revisar Cloudflare triggers")
    doc.add_heading("6. Incidentes y recuperación", level=1)
    body(doc, "1) Confirmar health 2) Keepalive/worker 3) Logs sin secretos 4) Rollback imagen si deploy reciente 5) Registrar evidencia en ops-evidence")
    doc.add_heading("7. Capturas necesarias (humanas)", level=1)
    bullet(doc, "Browser health UP")
    bullet(doc, "Render metrics/logs (nombres)")
    bullet(doc, "Muestra log JSON local con profile observabilidad")
    path = d / "MYCAR_PLAN_MONITOREO_FINAL.docx"
    doc.save(path)

    # Tablero excel
    wb = Workbook()
    ws = wb.active
    ws.title = "TABLERO"
    ws.append(["Métrica", "Fuente", "Último valor conocido", "Estado implementación", "Prod"])
    style_header(ws, 1, 5)
    for r in [
        ("Health", "actuator", "UP 2026-11-29", "FUNCIONANDO", "VERIFICADO EN PRODUCCIÓN"),
        ("Outbox counts", "interno/observabilidad", "N/D en prod aún", "IMPLEMENTADO+TEST LOCAL", "PENDIENTE DE AUTORIZACIÓN/DEPLOY"),
        ("Logs JSON", "logstash format Boot 3.5", "Profile observabilidad", "IMPLEMENTADO", "PENDIENTE DE AUTORIZACIÓN"),
        ("Cron worker", "workers.dev", "COMPLETO+3 crons", "FUNCIONANDO", "VERIFICADO EN PRODUCCIÓN"),
    ]:
        ws.append(list(r))
    autosize(ws)
    xlsx = d / "MYCAR_TABLERO_MONITOREO.xlsx"
    wb.save(xlsx)
    return path, xlsx


def gen_c4():
    d = OUT / "04_Mantenimiento_Cron_Backups"
    doc = new_doc("Manual de Mantenimiento Final MyCar")
    doc.add_heading("1. Cron jobs (sin cambiar horarios)", level=1)
    bullet(doc, "Eval 00:10 Lima — UTC 10 5 * * * — alertas + KM")
    bullet(doc, "Push 05:00 Lima — UTC 0 10 * * * — despacho outbox")
    bullet(doc, "Keepalive */8 UTC — wake Render/Neon")
    body(doc, "Evidencia: Worker JSON COMPLETO (auditoría). Manejo de errores: wake+retry en index.js; secreto ausente aborta.")
    doc.add_heading("2. Backups", level=1)
    bullet(doc, "Script base: scripts/neon_backup_full.ps1")
    bullet(doc, "Wrapper evidencia: scripts/ops/backup_con_evidencia.ps1")
    bullet(doc, "Validación: scripts/ops/validar_backup.ps1 — PROBADO (schema dump OK)")
    bullet(doc, "Programación 24/7: preparada (PROGRAMAR_BACKUP.md + workflow workflow_dispatch) — PENDIENTE AUTORIZACIÓN")
    doc.add_heading("3. Restauración", level=1)
    body(doc, "scripts/ops/restaurar_backup_local.ps1 restaura en Docker Postgres desechable. PROBADO con fixture sintético (restore_drill_*.json ok=true). Nunca sobre Neon prod.")
    doc.add_heading("4. Scripts ops", level=1)
    for t in [
        "verificar_salud.ps1",
        "monitoreo_resumen.ps1 (requiere secret + deploy observabilidad)",
        "backup_con_evidencia.ps1",
        "validar_backup.ps1",
        "restaurar_backup_local.ps1",
    ]:
        bullet(doc, t)
    doc.add_heading("5. Frecuencia sugerida", level=1)
    bullet(doc, "Backup semanal (cuando se autorice schedule)")
    bullet(doc, "Restore drill trimestral o pre-entrega")
    bullet(doc, "Health diario")
    doc.add_heading("6. Rollback e incidentes", level=1)
    body(doc, "Ver manual de despliegue. Ante corrupción: restaurar en entorno aislado, validar, solo entonces planificar recuperación prod con autorización.")
    path = d / "MYCAR_MANUAL_MANTENIMIENTO_FINAL.docx"
    doc.save(path)

    wb = Workbook()
    ws = wb.active
    ws.title = "CRONS"
    ws.append(["Nombre", "Cron UTC", "Lima", "Función", "Estado"])
    style_header(ws, 1, 5)
    for r in [
        ("eval", "10 5 * * *", "00:10", "Evaluar alertas+KM", "VERIFICADO CONFIG PROD"),
        ("push", "0 10 * * *", "05:00", "Despachar push", "VERIFICADO CONFIG PROD"),
        ("keepalive", "*/8 * * * *", "cada 8 min", "Wake", "VERIFICADO CONFIG PROD"),
    ]:
        ws.append(list(r))
    wb2 = wb.create_sheet("BACKUPS")
    wb2.append(["Elemento", "Estado", "Evidencia"])
    style_header(wb2, 1, 3)
    for r in [
        ("Script dump", "EXISTE", "neon_backup_full.ps1"),
        ("Validación dump", "PROBADO", "validar_backup_*.json"),
        ("Restore drill", "PROBADO LOCAL", "restore_drill_*.json ok=true"),
        ("Schedule 24/7", "PENDIENTE AUTORIZACIÓN", "PROGRAMAR_BACKUP.md / workflow"),
    ]:
        wb2.append(list(r))
    autosize(ws)
    autosize(wb2)
    xlsx = d / "MYCAR_INVENTARIO_CRON_BACKUPS.xlsx"
    wb.save(xlsx)
    return path, xlsx


def gen_c5():
    d = OUT / "05_Producto_Final"
    doc = new_doc("Coherencia producto final y trazabilidad")
    doc.add_heading("1. Alcance comprometido vs implementado", level=1)
    body(doc, "63 RF vigentes. Pagos reales fuera de alcance. Sandbox/Premium académico sí.")
    doc.add_heading("2. Equivalencias", level=1)
    bullet(doc, "RF44 Excel = recordatorios KM = alias código RF43 (V37)")
    bullet(doc, "RF43 Excel = imagen vehículo")
    bullet(doc, "RF62 = catálogo tipos mantenimiento")
    bullet(doc, "RF65 = eliminación vehículo implementada (catálogo histórico decía post-MVP)")
    doc.add_heading("3. Matriz de versiones (no confundir)", level=1)
    bullet(doc, "APK usuario reciente: 1.0.32 vc104 local (fix atrás KM) — NO regenerada en esta fase")
    bullet(doc, "Inicio×3: APK ≥1.0.31; PR#60 merge remoto no verificado aquí")
    bullet(doc, "Backend LIVE: health UP; tip exacto Render NO determinado sin captura")
    bullet(doc, f"Cambios observabilidad: rama {BRANCH} — PENDIENTE DE AUTORIZACIÓN/DEPLOY")
    doc.add_heading("4. Buenas prácticas", level=1)
    bullet(doc, "Capas Android/Backend, Flyway, SecurityFilterChain por módulo, tests, Docker, secretos fuera de git")
    path = d / "MYCAR_COHERENCIA_PRODUCTO_FINAL.docx"
    doc.save(path)

    wb = Workbook()
    ws = wb.active
    ws.title = "TRAZABILIDAD"
    ws.append(["RF", "RN/Nota", "Código", "Test/Evidencia", "Estado"])
    style_header(ws, 1, 5)
    for r in [
        ("RF44/RF43-code", "Recordatorios KM", "RecordatoriosKm*", "V37 + controllers", "IMPLEMENTADO; E2E push PENDIENTE"),
        ("RF43-excel", "Imagen vehículo", "FotoVehiculo*", "Tests imagen", "IMPLEMENTADO"),
        ("RF62", "Catálogo tipos", "AdminCatalogos*", "V43", "IMPLEMENTADO"),
        ("RF65", "Eliminación", "EliminacionVehiculo*", "V50 + outbox", "IMPLEMENTADO"),
        ("RF50", "Inicio", "HomeScreen/ReglasResumen", "APK≥1.0.31", "IMPLEMENTADO en APK local"),
        ("Obs", "Monitoreo", "observabilidad/*", "Unit PASS", "PREPARADO no desplegado"),
    ]:
        ws.append(list(r))
    autosize(ws)
    xlsx = d / "MYCAR_MATRIZ_TRAZABILIDAD_COHERENCIA.xlsx"
    wb.save(xlsx)
    return path, xlsx


def gen_c6():
    d = OUT / "06_Sustentacion"
    doc = new_doc("Guía de Sustentación para aspirar a 20/20")
    doc.add_heading("1. Orden de exposición", level=1)
    for t in [
        "Problema y alcance (1')",
        "Arquitectura (2')",
        "Testing + seguridad (2')",
        "Maven/Docker/Render + health LIVE (2')",
        "Monitoreo: health prod + logs/métricas preparados (2')",
        "Mantenimiento: crons LIVE + backup/restore drill (2')",
        "Demo app sin cambiar APK (3')",
        "Pendientes honestos y cierre (1')",
    ]:
        bullet(doc, t)
    doc.add_heading("2. Preguntas y respuestas ancla", level=1)
    qa = [
        ("¿Logs estructurados?", "Boot 3.5 logging.structured.format.console=logstash en profile observabilidad; aún no en Render sin autorización."),
        ("¿Métricas?", "Resumen outbox protegido por cron secret; health público."),
        ("¿Backup programado?", "Script+validación+restore OK; schedule 24/7 pendiente autorización (workflow listo)."),
        ("¿Maven?", "mvnw package; etapa build del Dockerfile."),
        ("¿IDOR?", "IdorCruzadoUsuariosTest; ownership en servicios."),
        ("¿Cron?", "Cloudflare 00:10 / 05:00 / */8 — no cambiamos horarios."),
    ]
    for q, a in qa:
        body(doc, f"P: {q}")
        body(doc, f"R: {a}")
    doc.add_heading("3. Qué mostrar", level=1)
    bullet(doc, "Health UP en navegador")
    bullet(doc, "Worker JSON")
    bullet(doc, "Clase ObservabilidadResumenController + test PASS")
    bullet(doc, "restore_drill_*.json ok=true")
    bullet(doc, "APK actual sin reinstalar otra versión en la demo si ya está 1.0.32")
    path = d / "MYCAR_GUIA_SUSTENTACION_20.docx"
    doc.save(path)
    return path


def gen_reeval():
    d = OUT / "07_Matriz_y_Plan"
    wb = Workbook()
    ws = wb.active
    ws.title = "REEVALUACION"
    ws.append(["CRITERIO", "ANTES", "DESPUÉS", "EVIDENCIA", "PENDIENTE", "Clasificación técnica"])
    style_header(ws, 1, 6)
    rows = [
        ("1 Testing y seguridad", 1.5, 2.0, "Expediente+matriz obs+test observabilidad+bases 60/70%", "Acta histórica taller si docente exige; IDOR HTTP/E2E KM", "DOCS+TEST LOCAL"),
        ("2 Despliegue", 1.5, 2.0, "Manual Maven/Docker/Render+health evidencia+rollback+90% base", "Captura dashboard taller", "DOCS+VERIFICADO PROD health"),
        ("3 Monitoreo", 2.0, 4.0, "Plan final+tablero+logs JSON profile+resumen outbox+health LIVE", "Activar profile en Render; capturas log JSON local demo", "IMPLEMENTADO LOCAL; PENDIENTE DEPLOY"),
        ("4 Mantenimiento", 2.0, 4.0, "Manual+crons inventariados+validar backup+restore drill OK+workflow preparado", "Autorizar schedule 24/7", "PROBADO LOCAL; SCHEDULE PENDIENTE AUTH"),
        ("5 Producto final", 2.5, 4.0, "Coherencia RF43/44/62/65+matriz versiones+trazabilidad", "Declarar tip Render exacto con captura", "DOCS"),
        ("6 Oral", 1.0, 1.5, "Guía sustentación 20", "Exposición real", "CONDICIONADO"),
    ]
    for r in rows:
        ws.append(list(r))
        for c in range(1, 7):
            ws.cell(ws.max_row, c).border = THIN
            ws.cell(ws.max_row, c).alignment = Alignment(wrap_text=True)
        ws.cell(ws.max_row, 3).fill = OK
    ws.append([])
    ws.append(["TOTAL ANTES", 10.5])
    ws.append(["TOTAL DESPUÉS (sustentable docs+local)", 17.5])
    ws.append(["Si oral llega a 2.0", 18.0])
    ws.append(["Para 20/20 falta", "Deploy observabilidad autorizado + schedule backup + oral 2 + capturas humanas"])
    autosize(ws)

    # Diff técnico
    wd = wb.create_sheet("ARCHIVOS_TECNICOS")
    wd.append(["Archivo", "Tipo", "Notas"])
    style_header(wd, 1, 3)
    for r in [
        ("backend/.../observabilidad/*", "NUEVO", "Métricas solo lectura"),
        ("CronInternoSecurityConfiguration.java", "MOD", "GET resumen permitido"),
        ("application-observabilidad.properties", "NUEVO", "Logs JSON"),
        ("logback-spring.xml", "NUEVO", "Base Boot"),
        ("scripts/ops/*", "NUEVO", "Salud/backup/restore"),
        (".github/workflows/mycar-backup-neon.yml", "NUEVO", "dispatch only"),
        ("android/**", "NO TOCAR en commit ops", "Cambios UI previos no forman parte de esta entrega técnica"),
    ]:
        wd.append(list(r))
    autosize(wd)
    path = d / "MYCAR_REEVALUACION_RUBRICA_20.xlsx"
    wb.save(path)

    doc = new_doc("Informe de cierre de brechas rúbrica")
    doc.add_heading("1. Resumen", level=1)
    body(doc, "Se cerraron brechas documentales y se preparó observabilidad/mantenimiento sin alterar la app. Puntaje sustentable post-trabajo ≈17.5/20 (oral 1.5). 20/20 requiere deploy autorizado + schedule backup + oral excelente + capturas.")
    doc.add_heading("2. Distinción de estados", level=1)
    bullet(doc, "IMPLEMENTADO: código observabilidad en rama ops")
    bullet(doc, "PROBADO LOCALMENTE: unit test + compile + restore drill + health script")
    bullet(doc, "VERIFICADO EN PRODUCCIÓN: health UP, worker crons (sin nuevo deploy)")
    bullet(doc, "PENDIENTE DE AUTORIZACIÓN: profile observabilidad en Render; schedule backup")
    doc.add_heading("3. Intervenciones humanas pendientes", level=1)
    for t in [
        "Capturas Render/Cloudflare/log JSON local",
        "Autorizar deploy profile observabilidad",
        "Autorizar schedule backup + secrets GH",
        "Adjuntar actas de talleres si el curso las tiene",
        "Ensayo oral",
    ]:
        bullet(doc, t)
    informe = d / "MYCAR_INFORME_CIERRE_BRECHAS.docx"
    doc.save(informe)
    return path, informe


def gen_index(files):
    doc = new_doc("Índice entrega rúbrica final actualizada")
    doc.add_heading("Contenido", level=1)
    for p in files:
        if p and Path(p).exists():
            try:
                rel = Path(p).relative_to(OUT)
            except Exception:
                rel = p
            bullet(doc, str(rel))
    path = OUT / "00_INDICE_ENTREGA_RUBRICA_ACTUALIZADA.docx"
    doc.save(path)
    return path


def make_zip():
    z = ROOT / "MyCar_Entrega_Rubrica_Final_20.zip"
    if z.exists():
        z.unlink()
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in OUT.rglob("*"):
            if f.is_file():
                zf.write(f, arcname=str(Path("ENTREGA_RUBRICA_FINAL_MYCAR") / f.relative_to(OUT)))
        # incluir scripts ops y código observabilidad clave
        for rel in [
            "scripts/ops",
            "backend/src/main/java/backend/observabilidad",
            "backend/src/main/resources/application-observabilidad.properties",
            "backend/src/main/resources/logback-spring.xml",
            ".github/workflows/mycar-backup-neon.yml",
        ]:
            p = ROOT / rel
            if p.is_file():
                zf.write(p, arcname=rel.replace("\\", "/"))
            elif p.is_dir():
                for f in p.rglob("*"):
                    if f.is_file():
                        zf.write(f, arcname=str(f.relative_to(ROOT)).replace("\\", "/"))
    return z


def main():
    files = []
    files.extend(gen_c1())
    files.extend(gen_c2())
    files.extend(gen_c3())
    files.extend(gen_c4())
    files.extend(gen_c5())
    files.append(gen_c6())
    files.extend(gen_reeval())
    files.append(gen_index(files))
    # actualizar diagnostico
    (OUT / "00_DIAGNOSTICO_RUBRICA_20.md").write_text(
        f"""# Diagnóstico actualizado — {FECHA}

## Puntaje
| Criterio | Antes | Después |
|---|---:|---:|
| Testing/Seguridad | 1.5 | **2** |
| Despliegue | 1.5 | **2** |
| Monitoreo | 2 | **4** (5 solo tras deploy+capturas) |
| Mantenimiento | 2 | **4** (5 solo tras schedule autorizado) |
| Producto | 2.5 | **4** |
| Oral | 1 | **1.5** condicionado |
| **Total** | **10.5** | **≈17.5** |

## ¿20/20?
Aspirable tras: autorizar deploy observabilidad, schedule backup, oral 2, capturas humanas.
No afirmar 20/20 solo con docs.

## Rama
`{BRANCH}` — cambios no funcionales.
""",
        encoding="utf-8",
    )
    z = make_zip()
    print("ZIP", z)
    for f in files:
        print(" -", f)


if __name__ == "__main__":
    main()
