package backend.notificaciones.service;

import backend.monitoreo.IdentificadorMonitoreo;
import backend.monitoreo.OperacionCriticaLogger;
import backend.monitoreo.OperacionCriticaLogger.Resultado;
import backend.notificaciones.api.dto.ContratoPreferenciasNotificacion;
import backend.notificaciones.dao.PreferenciaNotificacionJdbcDao;
import backend.notificaciones.model.ErrorNotificaciones;
import java.util.Locale;
import java.util.Set;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * RF48: consultar/guardar preferencias de envío externo.
 * No crea notificaciones, no modifica alertas, no silencia bandeja RF46.
 * {@code kilometraje_on} es campo heredado de API (compatibilidad UI antigua).
 * Autoridad funcional RF43 = interruptor en Perfil → Recordatorios de kilometraje;
 * el outbox push de KM no usa {@code kilometraje_on} para autorizar envío.
 */
@Service
public class PreferenciaNotificacionService {
    private static final Set<String> PERMISOS = Set.of("NO_SOLICITADO", "CONCEDIDO", "DENEGADO");

    private final PreferenciaNotificacionJdbcDao dao;

    public PreferenciaNotificacionService(PreferenciaNotificacionJdbcDao dao) {
        this.dao = dao;
    }

    @Transactional
    public ContratoPreferenciasNotificacion.PreferenciasResponse consultar(long usuario) {
        dao.asegurarFila(usuario);
        return dao.consultar(usuario).orElseThrow(() -> new ErrorNotificaciones(
                "PREFERENCIAS_NO_DISPONIBLES", "No pudimos cargar tus preferencias."));
    }

    @Transactional
    public ContratoPreferenciasNotificacion.PreferenciasResponse guardar(
            long usuario, ContratoPreferenciasNotificacion.PreferenciasRequest req) {
        try {
        if (req == null
                || req.mantenimiento() == null
                || req.soat() == null
                || req.kilometraje() == null) {
            // kilometraje_on es campo heredado de API (compatibilidad).
            // Autoridad funcional de RF43 = interruptor en Perfil → Recordatorios de kilometraje.
            throw new ErrorNotificaciones(
                    "DATOS_INVALIDOS", "Indica mantenimiento, SOAT y kilometraje (ON/OFF).");
        }
        String permiso = normalizarPermiso(req.permisoDispositivo());
        var respuesta = dao.actualizar(
                usuario, req.mantenimiento(), req.soat(), req.kilometraje(), permiso);
        OperacionCriticaLogger.info("notificaciones", "RF48", "guardar preferencias",
                "Preferencias de notificación guardadas",
                IdentificadorMonitoreo.deUsuario(usuario), Resultado.OK);
        return respuesta;
        } catch (ErrorNotificaciones ex) {
            OperacionCriticaLogger.warn("notificaciones", "RF48", "guardar preferencias",
                    "Guardado rechazado: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.FALLO);
            throw ex;
        }
    }

    /** EA04: reconciliar permiso OS sin cambiar categorías. */
    @Transactional
    public ContratoPreferenciasNotificacion.PreferenciasResponse actualizarPermisoDispositivo(
            long usuario, String permisoRaw) {
        try {
        String permiso = normalizarPermiso(permisoRaw);
        var respuesta = dao.actualizarSoloPermiso(usuario, permiso);
        OperacionCriticaLogger.info("notificaciones", "RF48", "actualizar permiso dispositivo",
                "Permiso de notificaciones actualizado",
                IdentificadorMonitoreo.deUsuario(usuario), Resultado.OK);
        return respuesta;
        } catch (ErrorNotificaciones ex) {
            OperacionCriticaLogger.warn("notificaciones", "RF48", "actualizar permiso dispositivo",
                    "Actualización de permiso rechazada: " + ex.codigo(),
                    IdentificadorMonitoreo.deUsuario(usuario), Resultado.FALLO);
            throw ex;
        }
    }

    private static String normalizarPermiso(String raw) {
        if (raw == null || raw.isBlank()) {
            return "NO_SOLICITADO";
        }
        String p = raw.trim().toUpperCase(Locale.ROOT);
        if (!PERMISOS.contains(p)) {
            throw new ErrorNotificaciones("DATOS_INVALIDOS", "Permiso de dispositivo no válido.");
        }
        return p;
    }
}
