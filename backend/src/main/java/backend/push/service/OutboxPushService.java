package backend.push.service;

import backend.monitoreo.IdentificadorMonitoreo;
import backend.monitoreo.OperacionCriticaLogger;
import backend.monitoreo.OperacionCriticaLogger.Resultado;
import backend.notificaciones.dao.PreferenciaNotificacionJdbcDao;
import backend.push.PushNotificationSender;
import backend.push.PushNotificationSender.MensajePush;
import backend.push.PushNotificationSender.ResultadoEnvio;
import backend.push.dao.AlertaPushControlJdbcDao;
import backend.push.dao.DispositivoPushJdbcDao;
import backend.push.dao.OutboxPushJdbcDao;
import backend.push.dao.OutboxPushJdbcDao.OutboxFila;
import backend.push.horario.VentanaPushLima;
import java.util.List;
import java.util.Optional;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Lazy;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

@Service
public class OutboxPushService {

    private final OutboxPushJdbcDao outbox;
    private final DispositivoPushJdbcDao dispositivos;
    private final PushNotificationSender sender;
    private final JdbcTemplate jdbc;
    private final PreferenciaNotificacionJdbcDao preferencias;
    private final ObjectProvider<AlertaPushControlJdbcDao> pushControl;
    private final VentanaPushLima ventana;
    private final boolean simularEnvio;

    public OutboxPushService(
            OutboxPushJdbcDao outbox,
            DispositivoPushJdbcDao dispositivos,
            @Lazy PushNotificationSender sender,
            JdbcTemplate jdbc,
            PreferenciaNotificacionJdbcDao preferencias,
            ObjectProvider<AlertaPushControlJdbcDao> pushControl,
            VentanaPushLima ventana,
            @Value("${mycar.fcm.simular-envio:false}") boolean simularEnvio) {
        this.outbox = outbox;
        this.dispositivos = dispositivos;
        this.sender = sender;
        this.jdbc = jdbc;
        this.preferencias = preferencias;
        this.pushControl = pushControl;
        this.ventana = ventana;
        this.simularEnvio = simularEnvio;
    }

    /** Encola tras commit. No marca control de frecuencia (solo ENVIADO lo hace). */
    public void encolarTrasCommit(
            long usuario, Long idAlerta, String categoria, String titulo, String cuerpo,
            String destino, String claveIdempotencia) {
        Runnable accion = () -> encolarAhora(
                usuario, idAlerta, categoria, titulo, cuerpo, destino, claveIdempotencia,
                List.of(), List.of());
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    accion.run();
                }
            });
        } else {
            accion.run();
        }
    }

    /** Compat: solo alertas en el resumen. */
    public Optional<Long> encolarAhora(
            long usuario, Long idAlerta, String categoria, String titulo, String cuerpo,
            String destino, String claveIdempotencia, List<Long> alertasResumen) {
        return encolarAhora(usuario, idAlerta, categoria, titulo, cuerpo, destino,
                claveIdempotencia, alertasResumen, List.of());
    }

    /**
     * @return id_outbox si se insertó fila nueva; empty si ya existía la clave (no es entrega).
     */
    public Optional<Long> encolarAhora(
            long usuario, Long idAlerta, String categoria, String titulo, String cuerpo,
            String destino, String claveIdempotencia,
            List<Long> alertasResumen, List<Long> notificacionesResumen) {
        Long idNotif = idAlerta != null ? resolverIdNotificacion(usuario, idAlerta) : null;
        if (idNotif == null && notificacionesResumen != null && notificacionesResumen.size() == 1) {
            idNotif = notificacionesResumen.get(0);
        }
        Optional<Long> id = outbox.encolarSiNuevo(
                usuario, idAlerta, idNotif, categoria, titulo, cuerpo, destino, claveIdempotencia);
        if (id.isEmpty()) {
            return id;
        }
        if (alertasResumen != null && !alertasResumen.isEmpty()) {
            outbox.vincularAlertas(id.get(), alertasResumen);
        } else if (idAlerta != null) {
            outbox.vincularAlertas(id.get(), List.of(idAlerta));
        }
        if (notificacionesResumen != null && !notificacionesResumen.isEmpty()) {
            outbox.vincularNotificaciones(id.get(), notificacionesResumen);
        }
        return id;
    }

    private Long resolverIdNotificacion(long usuario, Long idAlerta) {
        if (idAlerta == null) {
            return null;
        }
        return jdbc.query("""
                SELECT id_notificacion FROM mycar.notificacion
                WHERE id_usuario = ? AND id_alerta = ?
                LIMIT 1
                """, rs -> rs.next() ? rs.getLong(1) : null, usuario, idAlerta);
    }

    /** Resuelve vehículo para deep link (SOAT/detalle). Outbox histórico no guardaba id_vehiculo. */
    private Long resolverIdVehiculo(OutboxFila f) {
        if (f.idAlerta() != null) {
            Long id = jdbc.query("""
                    SELECT id_vehiculo FROM mycar.alerta WHERE id_alerta = ?
                    """, rs -> rs.next() ? rs.getLong(1) : null, f.idAlerta());
            if (id != null) {
                return id;
            }
        }
        if (f.idNotificacion() != null) {
            return jdbc.query("""
                    SELECT id_vehiculo FROM mycar.notificacion WHERE id_notificacion = ?
                    """, rs -> rs.next() ? (Long) rs.getObject(1) : null, f.idNotificacion());
        }
        return null;
    }

    /** SOAT: destino explícito para que la APK abra Consultar SOAT (no solo bandeja). */
    private static String destinoEfectivo(OutboxFila f) {
        if ("SOAT".equalsIgnoreCase(f.categoria())) {
            return "SOAT";
        }
        return f.destino() == null || f.destino().isBlank() ? "BANDEJA" : f.destino();
    }

    /**
     * Despacha lote PENDIENTE/ERROR (todas las categorías).
     * ENVIADO ≠ encolado: solo tras FCM OK (o simular-envio) se actualiza control.
     * Preferencias se revalidan aquí (no memoria stale).
     */
    @Transactional
    public int procesarLote(int limite) {
        if ("NONE".equals(sender.proveedor()) && !simularEnvio) {
            return 0;
        }
        List<OutboxFila> filas = outbox.reclamarPendientes(limite);
        int enviados = 0;
        for (OutboxFila f : filas) {
            if (!rf48Permite(f.idUsuario(), f.categoria())) {
                outbox.marcar(f.idOutbox(), "OMITIDO", "rf48_off");
                continue;
            }
            if (!sigueVigenteParaEnvio(f)) {
                outbox.marcar(f.idOutbox(), "OMITIDO", "vehiculo_o_alerta_no_vigente");
                continue;
            }
            if (simularEnvio || "NONE".equals(sender.proveedor())) {
                outbox.marcar(f.idOutbox(), "ENVIADO", "simulado");
                monitorearEstadoOutbox(f, "ENVIADO", "simulado");
                registrarControlTrasEnvio(f);
                enviados++;
                continue;
            }
            var tokens = dispositivos.listarActivos(f.idUsuario(), sender.proveedor());
            if (tokens.isEmpty()) {
                outbox.marcar(f.idOutbox(), "OMITIDO", "sin_tokens");
                continue;
            }
            Long idVehiculo = resolverIdVehiculo(f);
            String destino = destinoEfectivo(f);
            boolean algunOk = false;
            boolean temporal = false;
            for (var t : tokens) {
                ResultadoEnvio r = sender.enviar(new MensajePush(
                        t.token(), f.titulo(), f.cuerpo(),
                        destino,
                        f.idAlerta(), f.idNotificacion(), idVehiculo, f.categoria()));
                switch (r) {
                    case ENVIADO -> algunOk = true;
                    case TOKEN_INVALIDO -> dispositivos.desactivarPorToken(sender.proveedor(), t.token());
                    case ERROR_TEMPORAL -> temporal = true;
                    case OMITIDO -> { /* no-op */ }
                }
            }
            if (algunOk) {
                outbox.marcar(f.idOutbox(), "ENVIADO", null);
                monitorearEstadoOutbox(f, "ENVIADO", null);
                registrarControlTrasEnvio(f);
                enviados++;
            } else if (temporal) {
                outbox.marcar(f.idOutbox(), "ERROR", "temporal");
                monitorearEstadoOutbox(f, "ERROR", "temporal");
            } else {
                outbox.marcar(f.idOutbox(), "OMITIDO", "sin_entrega");
            }
        }
        return enviados;
    }

    private void monitorearEstadoOutbox(OutboxFila f, String estado, String detalle) {
        String msg = "Outbox " + f.idOutbox() + " marcado " + estado
                + (detalle == null || detalle.isBlank() ? "" : " (" + detalle + ")");
        String id = IdentificadorMonitoreo.deUsuario(f.idUsuario());
        if ("ENVIADO".equals(estado)) {
            OperacionCriticaLogger.info(
                    "push", "RF48", "procesar envío outbox", msg, id, Resultado.OK);
        } else {
            OperacionCriticaLogger.warn(
                    "push", "RF48", "procesar envío outbox", msg, id, Resultado.FALLO);
        }
    }

    private void registrarControlTrasEnvio(OutboxFila f) {
        String cat = f.categoria();
        if (!"MANTENIMIENTO".equals(cat) && !"SOAT".equals(cat)) {
            return;
        }
        AlertaPushControlJdbcDao ctrl = pushControl.getIfAvailable();
        if (ctrl == null) {
            return;
        }
        var hoy = ventana.hoyLima();
        String motivo = motivoDesdeClave(f.claveIdempotencia());
        List<Long> ids = outbox.alertasDeOutbox(f.idOutbox());
        if (ids.isEmpty() && f.idAlerta() != null) {
            ids = List.of(f.idAlerta());
        }
        String estadoCiclo = estadoCicloDesdeMotivo(motivo, cat);
        for (Long idAlerta : ids) {
            String estado = estadoCiclo != null ? estadoCiclo : estadoAlerta(idAlerta);
            if (estado != null) {
                ctrl.upsertEnvio(idAlerta, estado, hoy, motivo);
            }
        }
    }

    private String estadoAlerta(long idAlerta) {
        return jdbc.query("""
                SELECT estado FROM mycar.alerta WHERE id_alerta = ?
                """, rs -> rs.next() ? rs.getString(1) : null, idAlerta);
    }

    private static String motivoDesdeClave(String clave) {
        if (clave == null) {
            return "ENTRADA_ESTADO";
        }
        if (clave.contains(":VENCIDAS:") || clave.startsWith("MANTENIMIENTO:USR:")
                || clave.startsWith("SOAT:USR:") || clave.startsWith("KILOMETRAJE:USR:")) {
            return clave.contains(":VENCIDAS:") ? "RESUMEN_VENCIDAS" : "RESUMEN_CATEGORIA";
        }
        // Claves nuevas: ...:MOTIVO:ESTADO — contains cubre también el formato legacy ...:MOTIVO
        if (clave.contains(":INMEDIATO_KM")) {
            return "INMEDIATO_KM";
        }
        if (clave.contains(":HITO_SOAT")) {
            return "HITO_SOAT";
        }
        if (clave.contains(":RECORDATORIO")) {
            return "RECORDATORIO";
        }
        if (clave.contains(":ENTRADA_ESTADO")) {
            return "ENTRADA_ESTADO";
        }
        if (clave.startsWith("LEGACY:")) {
            return "ENTRADA_ESTADO";
        }
        return "ENTRADA_ESTADO";
    }

    private static String estadoCicloDesdeMotivo(String motivo, String categoria) {
        if ("RESUMEN_VENCIDAS".equals(motivo)) {
            return "VENCIDA";
        }
        return null;
    }

    /**
     * Revalidación inmediata antes de envío.
     * KILOMETRAJE: interruptor RF43 (config_recordatorio_km_usuario), no kilometraje_on heredado.
     */
    /**
     * No despachar si la alerta ya no es operativa o el vehículo dejó de estar VIGENTE.
     * Resúmenes sin id_alerta: se validan vía junction outbox_push_alerta.
     */
    private boolean sigueVigenteParaEnvio(OutboxFila f) {
        if (f.idAlerta() != null) {
            Boolean ok = jdbc.query("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM mycar.alerta a
                        JOIN mycar.vehiculo v ON v.id_vehiculo = a.id_vehiculo
                        WHERE a.id_alerta = ?
                          AND a.estado IN ('PROXIMA', 'PENDIENTE', 'VENCIDA')
                          AND COALESCE(v.estado_registro, 'VIGENTE') = 'VIGENTE'
                          AND v.estado_vehiculo = 'ACTIVO'
                    )
                    """, rs -> rs.next() && rs.getBoolean(1), f.idAlerta());
            return Boolean.TRUE.equals(ok);
        }
        if (f.idNotificacion() != null) {
            Boolean ok = jdbc.query("""
                    SELECT EXISTS (
                        SELECT 1
                        FROM mycar.notificacion n
                        LEFT JOIN mycar.vehiculo v ON v.id_vehiculo = n.id_vehiculo
                        WHERE n.id_notificacion = ?
                          AND n.estado_gestion = 'PENDIENTE'
                          AND (
                            n.id_vehiculo IS NULL
                            OR (
                              COALESCE(v.estado_registro, 'VIGENTE') = 'VIGENTE'
                              AND v.estado_vehiculo = 'ACTIVO'
                            )
                          )
                    )
                    """, rs -> rs.next() && rs.getBoolean(1), f.idNotificacion());
            return Boolean.TRUE.equals(ok);
        }
        // Resumen: si tiene alertas vinculadas, al menos una debe seguir operativa
        List<Long> ids = outbox.alertasDeOutbox(f.idOutbox());
        if (!ids.isEmpty()) {
            for (Long idAlerta : ids) {
                Boolean ok = jdbc.query("""
                        SELECT EXISTS (
                            SELECT 1
                            FROM mycar.alerta a
                            JOIN mycar.vehiculo v ON v.id_vehiculo = a.id_vehiculo
                            WHERE a.id_alerta = ?
                              AND a.estado IN ('PROXIMA', 'PENDIENTE', 'VENCIDA')
                              AND COALESCE(v.estado_registro, 'VIGENTE') = 'VIGENTE'
                              AND v.estado_vehiculo = 'ACTIVO'
                        )
                        """, rs -> rs.next() && rs.getBoolean(1), idAlerta);
                if (Boolean.TRUE.equals(ok)) {
                    return true;
                }
            }
            return false;
        }
        return true;
    }

    private boolean rf48Permite(long usuario, String categoria) {
        preferencias.asegurarFila(usuario);
        var pref = preferencias.consultar(usuario).orElse(null);
        if (pref == null) {
            return false;
        }
        String permiso = pref.permisoDispositivo();
        // DENEGADO bloquea. CONCEDIDO permite.
        // NO_SOLICITADO + token activo: mismo criterio estable pre-cierre (512cfeb0).
        if ("DENEGADO".equalsIgnoreCase(permiso)) {
            return false;
        }
        if (!"CONCEDIDO".equalsIgnoreCase(permiso)
                && dispositivos.listarActivos(usuario, sender.proveedor()).isEmpty()) {
            return false;
        }
        return switch (categoria == null ? "" : categoria) {
            case "MANTENIMIENTO" -> pref.mantenimiento();
            case "SOAT" -> pref.soat();
            case "KILOMETRAJE" -> rf43GlobalActivo(usuario);
            case "LICENCIA" -> true;
            default -> false;
        };
    }

    private boolean rf43GlobalActivo(long usuario) {
        Boolean on = jdbc.query("""
                SELECT estado_recordatorios = 'ACTIVO'
                FROM mycar.config_recordatorio_km_usuario WHERE id_usuario = ?
                """, rs -> rs.next() && rs.getBoolean(1), usuario);
        return Boolean.TRUE.equals(on);
    }
}
