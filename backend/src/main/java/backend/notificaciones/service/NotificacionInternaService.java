package backend.notificaciones.service;

import backend.monitoreo.IdentificadorMonitoreo;
import backend.monitoreo.OperacionCriticaLogger;
import backend.monitoreo.OperacionCriticaLogger.Resultado;
import backend.notificaciones.api.dto.ContratoNotificaciones;
import backend.notificaciones.dao.NotificacionJdbcDao;
import backend.notificaciones.model.ErrorNotificaciones;
import backend.push.dao.AlertaPushControlJdbcDao;
import java.util.Locale;
import java.util.Set;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * RF46 consulta/filtro + RF47 marcar leída + sync interno desde RF22/23/24.
 * LEÍDA ≠ ATENDIDA. Preferencias externas (RF48) no silencian avisos internos.
 * Push FCM ya no se encola aquí: lo hace {@code RecordatorioPushService} (cron ≥05:00 / km).
 */
@Service
public class NotificacionInternaService {
    private static final Set<String> CATEGORIAS = Set.of(
            "TODAS", "MANTENIMIENTO", "SOAT", "KILOMETRAJE", "LICENCIA");
    private static final Set<String> PESTANAS = Set.of("PENDIENTES", "HISTORIAL");
    private static final Set<String> FILTROS_LECTURA = Set.of("TODAS", "NO_LEIDAS", "LEIDAS");
    private static final Set<String> ACTIVAS = Set.of("PROXIMA", "PENDIENTE", "VENCIDA");

    private final NotificacionJdbcDao dao;
    private final ObjectProvider<AlertaPushControlJdbcDao> pushControl;

    public NotificacionInternaService(
            NotificacionJdbcDao dao, ObjectProvider<AlertaPushControlJdbcDao> pushControl) {
        this.dao = dao;
        this.pushControl = pushControl;
    }

    /** RF22 / RF23 / reconciliación RF24: crea o actualiza aviso según estado de alerta. */
    @Transactional
    public void crearOActualizarSegunEstadoAlerta(long idAlerta) {
        var ctx = dao.cargarAlerta(idAlerta).orElse(null);
        if (ctx == null) {
            return;
        }
        sincronizarContexto(ctx);
    }

    /** Tras sync RF23 de un vehículo: reconcilia avisos de todas sus alertas. */
    @Transactional
    public void sincronizarAvisosVehiculo(long idVehiculo) {
        for (var ctx : dao.listarAlertasVehiculoParaAvisos(idVehiculo)) {
            sincronizarContexto(ctx);
        }
    }

    /** Tras sync RF23 de licencia: reconcilia avisos personales LICENCIA. */
    @Transactional
    public void sincronizarAvisosLicenciaUsuario(long idUsuario) {
        for (var ctx : dao.listarAlertasLicenciaUsuarioParaAvisos(idUsuario)) {
            sincronizarContexto(ctx);
        }
    }

    /** RF24 atención: aviso activo → ATENDIDA. */
    @Transactional
    public void marcarAtendidaPorAlerta(long idAlerta) {
        dao.marcarGestionSiActiva(idAlerta, "ATENDIDA");
        detenerPush(idAlerta);
    }

    /** RF24-EA08 A08.13: desactiva avisos pendientes al anular. */
    @Transactional
    public void desactivarAvisosPendientesAlertaAnulada(long idAlerta) {
        dao.desactivarPendientesDeAlerta(idAlerta);
        detenerPush(idAlerta);
    }

    @Transactional
    public ContratoNotificaciones.BandejaResponse consultarBandeja(
            long usuario, String pestanaRaw, String categoriaRaw) {
        return consultarBandeja(usuario, pestanaRaw, categoriaRaw, "TODAS");
    }

    @Transactional
    public ContratoNotificaciones.BandejaResponse consultarBandeja(
            long usuario, String pestanaRaw, String categoriaRaw, String filtroLecturaRaw) {
        String pestana = normalizarPestana(pestanaRaw);
        String categoria = normalizarCategoria(categoriaRaw);
        String filtroLectura = normalizarFiltroLectura(filtroLecturaRaw);
        dao.conciliarVigencia(usuario);
        int pendientesGestion = dao.contarPendientes(usuario);
        int noLeidas = dao.contarNoLeidas(usuario);
        int leidas = dao.contarLeidas(usuario);
        var lista = dao.listar(usuario, pestana, categoria, filtroLectura);
        return new ContratoNotificaciones.BandejaResponse(
                pestana, categoria, filtroLectura, pendientesGestion, noLeidas, leidas, lista);
    }

    @Transactional
    public ContratoNotificaciones.LeerResponse marcarLeida(long usuario, long idNotificacion) {
        try {
            var actual = dao.obtenerPropia(usuario, idNotificacion)
                    .orElseThrow(() -> new ErrorNotificaciones(
                            "NOTIFICACION_NO_ENCONTRADA", "No se pudo cargar esta notificación."));
            if (!actual.leida()) {
                dao.marcarLeida(usuario, idNotificacion);
            }
            var refresco = dao.obtenerPropia(usuario, idNotificacion)
                    .orElseThrow(() -> new ErrorNotificaciones(
                            "NOTIFICACION_NO_ENCONTRADA", "No se pudo cargar esta notificación."));
            var resp = new ContratoNotificaciones.LeerResponse(
                    refresco.idNotificacion(),
                    refresco.leida(),
                    refresco.estadoGestion(),
                    refresco.destino(),
                    refresco.idAlerta(),
                    refresco.idVehiculo());
            // Catálogo oficial: RF47 = marcar leída (RF46 = consultar bandeja, solo lectura).
            OperacionCriticaLogger.info("notificaciones", "RF47", "marcar notificación leída",
                    "Notificación marcada como leída",
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.OK);
            return resp;
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.error("notificaciones", "RF47", "marcar notificación leída",
                    "No se pudo marcar la notificación como leída",
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.FALLO);
            throw ex;
        }
    }

    /** RF47 — idempotente: solo filas propias no leídas del usuario autenticado. */
    @Transactional
    public ContratoNotificaciones.LeerTodasResponse marcarTodasLeidas(long usuario) {
        try {
            int marcadas = dao.marcarTodasLeidas(usuario);
            var resp = new ContratoNotificaciones.LeerTodasResponse(
                    marcadas, dao.contarNoLeidas(usuario), dao.contarLeidas(usuario));
            OperacionCriticaLogger.info("notificaciones", "RF47", "marcar todas leídas",
                    "Bandeja marcada en bloque (" + marcadas + " filas)",
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.OK);
            return resp;
        } catch (RuntimeException ex) {
            OperacionCriticaLogger.error("notificaciones", "RF47", "marcar todas leídas",
                    "No se pudo marcar todas como leídas",
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.FALLO);
            throw ex;
        }
    }

    /** Detalle vigente (relee alerta/KM); no muta LEÍDA. */
    @Transactional(readOnly = true)
    public ContratoNotificaciones.DetalleNotificacionDto consultarDetalle(long usuario, long idNotificacion) {
        try {
            var raw = dao.obtenerDetalleRaw(usuario, idNotificacion)
                    .orElseThrow(() -> new ErrorNotificaciones(
                            "NOTIFICACION_NO_ENCONTRADA", "No se pudo cargar esta notificación."));
            return DetalleNotificacionAssembler.ensamblar(raw, java.time.LocalDate.now(
                    java.time.ZoneId.of("America/Lima")));
        } catch (ErrorNotificaciones ex) {
            throw ex;
        } catch (RuntimeException ex) {
            throw new ErrorNotificaciones(
                    "ERROR_INTERNO",
                    "No se pudo armar el detalle del aviso.");
        }
    }

    private void sincronizarContexto(NotificacionJdbcDao.AlertaContexto ctx) {
        String estado = ctx.estado();
        if ("PROGRAMADA".equals(estado)) {
            return;
        }
        if (ACTIVAS.contains(estado)) {
            String cat = ctx.categoria() == null ? "MANTENIMIENTO" : ctx.categoria().toUpperCase(Locale.ROOT);
            String titulo;
            String cuerpo;
            String categoriaGuardar;
            if ("SOAT".equals(cat)) {
                titulo = tituloSoat(estado);
                cuerpo = cuerpoSoat(estado, ctx.placa());
                categoriaGuardar = "SOAT";
            } else if ("LICENCIA".equals(cat)) {
                titulo = tituloLicencia(estado);
                cuerpo = cuerpoLicencia(estado);
                categoriaGuardar = "LICENCIA";
            } else {
                titulo = tituloActivo(estado, ctx.etiquetaServicio());
                cuerpo = cuerpoActivo(estado, ctx.placa(), ctx.etiquetaServicio());
                categoriaGuardar = "MANTENIMIENTO";
            }
            dao.upsertPorAlerta(ctx.idUsuario(), ctx.idAlerta(), ctx.idVehiculo(),
                    categoriaGuardar, "PENDIENTE", titulo, cuerpo);
            // Push externo: solo RecordatorioPushService (cron / km). Evita duplicados con listado.
            return;
        }
        if ("REALIZADA".equals(estado)) {
            dao.marcarGestionSiActiva(ctx.idAlerta(), "ATENDIDA");
            detenerPush(ctx.idAlerta());
            return;
        }
        if ("ANULADA".equals(estado)) {
            dao.desactivarPendientesDeAlerta(ctx.idAlerta());
            detenerPush(ctx.idAlerta());
        }
    }

    private void detenerPush(long idAlerta) {
        var c = pushControl.getIfAvailable();
        if (c != null) {
            c.detener(idAlerta);
        }
    }

    private static String tituloActivo(String estado, String servicio) {
        return switch (estado) {
            case "PROXIMA" -> "Mantenimiento próximo: " + servicio;
            case "PENDIENTE" -> "Mantenimiento pendiente: " + servicio;
            case "VENCIDA" -> "Mantenimiento vencido: " + servicio;
            default -> "Alerta de mantenimiento: " + servicio;
        };
    }

    private static String cuerpoActivo(String estado, String placa, String servicio) {
        String base = placa + " · " + servicio;
        return switch (estado) {
            case "PROXIMA" -> "Se acerca el servicio. " + base;
            case "PENDIENTE" -> "Corresponde realizar el servicio. " + base;
            case "VENCIDA" -> "El servicio está atrasado. " + base;
            default -> base;
        };
    }

    private static String tituloSoat(String estado) {
        return switch (estado) {
            case "PROXIMA" -> "Próximo vencimiento del SOAT";
            case "PENDIENTE" -> "SOAT por vencer";
            case "VENCIDA" -> "SOAT vencido";
            default -> "Aviso SOAT";
        };
    }

    private static String cuerpoSoat(String estado, String placa) {
        String p = placa == null || placa.isBlank() ? "tu vehículo" : placa;
        return switch (estado) {
            case "PROXIMA" -> "Faltan 30 días o menos para el vencimiento del SOAT de " + p + ".";
            case "PENDIENTE" -> "Corresponde renovar el SOAT de " + p + ".";
            case "VENCIDA" -> "El SOAT de " + p + " está vencido.";
            default -> "Revisa el SOAT de " + p + ".";
        };
    }

    private static String tituloLicencia(String estado) {
        return switch (estado) {
            case "PROXIMA" -> "Próximo vencimiento de tu licencia";
            case "PENDIENTE" -> "Licencia por vencer";
            case "VENCIDA" -> "Licencia vencida";
            default -> "Aviso de licencia";
        };
    }

    private static String cuerpoLicencia(String estado) {
        return switch (estado) {
            case "PROXIMA" -> "Faltan 30 días o menos para el vencimiento de tu licencia de conducir.";
            case "PENDIENTE" -> "Corresponde renovar tu licencia de conducir.";
            case "VENCIDA" -> "Tu licencia de conducir está vencida.";
            default -> "Revisa el vencimiento de tu licencia de conducir.";
        };
    }

    private static String normalizarPestana(String raw) {
        String p = raw == null || raw.isBlank() ? "PENDIENTES" : raw.trim().toUpperCase(Locale.ROOT);
        if (!PESTANAS.contains(p)) {
            throw new ErrorNotificaciones("DATOS_INVALIDOS", "Pestaña no válida.");
        }
        return p;
    }

    private static String normalizarCategoria(String raw) {
        String c = raw == null || raw.isBlank() ? "TODAS" : raw.trim().toUpperCase(Locale.ROOT);
        if (!CATEGORIAS.contains(c)) {
            throw new ErrorNotificaciones("DATOS_INVALIDOS", "Categoría no válida.");
        }
        return c;
    }

    private static String normalizarFiltroLectura(String raw) {
        String f = raw == null || raw.isBlank() ? "TODAS" : raw.trim().toUpperCase(Locale.ROOT);
        if (!FILTROS_LECTURA.contains(f)) {
            throw new ErrorNotificaciones("DATOS_INVALIDOS", "Filtro de lectura no válido.");
        }
        return f;
    }
}
