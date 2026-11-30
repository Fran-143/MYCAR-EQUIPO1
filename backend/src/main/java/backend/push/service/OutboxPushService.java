package backend.push.service;

import backend.notificaciones.dao.PreferenciaNotificacionJdbcDao;
import backend.push.PushNotificationSender;
import backend.push.PushNotificationSender.MensajePush;
import backend.push.PushNotificationSender.ResultadoEnvio;
import backend.push.dao.AlertaPushControlJdbcDao;
import backend.push.dao.DispositivoPushJdbcDao;
import backend.push.dao.OutboxPushJdbcDao;
import backend.push.dao.OutboxPushJdbcDao.OutboxFila;
import backend.push.horario.VentanaPushLima;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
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
    private static final Logger log = LoggerFactory.getLogger(OutboxPushService.class);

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

    /**
     * LICENCIA: un solo outbox por alerta y día Lima. Actualiza contenido si ya estaba
     * PENDIENTE (p. ej. PENDIENTE→VENCIDA antes de las 05:00) y omite hermanos legacy.
     */
    public boolean encolarLicenciaDia(
            long usuario, long idAlerta, String titulo, String cuerpo, String destino, LocalDate hoyLima) {
        Long idNotif = resolverIdNotificacion(usuario, idAlerta);
        Optional<Long> id = outbox.encolarLicenciaDiaOActualizar(
                usuario, idAlerta, idNotif, titulo, cuerpo, destino, hoyLima);
        if (id.isEmpty()) {
            return false;
        }
        outbox.vincularAlertas(id.get(), List.of(idAlerta));
        outbox.omitirHermanosLicenciaPendientes(id.get(), idAlerta, hoyLima);
        return true;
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
        LocalDate hoyLima = ventana.hoyLima();
        for (OutboxFila f : filas) {
            if (!rf48Permite(f.idUsuario(), f.categoria())) {
                outbox.marcar(f.idOutbox(), "OMITIDO", "rf48_off");
                continue;
            }
            OutboxFila efectivo = f;
            if ("LICENCIA".equals(f.categoria()) && f.idAlerta() != null) {
                if (outbox.licenciaYaEnviadaHoy(f.idAlerta(), hoyLima)) {
                    outbox.marcar(f.idOutbox(), "OMITIDO", "licencia_ya_enviada_hoy");
                    continue;
                }
                // Un solo despacho/día: hermanos legacy (otra clave por estado) quedan OMITIDO.
                outbox.omitirHermanosLicenciaPendientes(f.idOutbox(), f.idAlerta(), hoyLima);
                efectivo = refrescarContenidoLicenciaSiAplica(f);
            }
            if (!sigueVigenteParaEnvio(efectivo)) {
                outbox.marcar(efectivo.idOutbox(), "OMITIDO", "vehiculo_o_alerta_no_vigente");
                continue;
            }
            if (simularEnvio || "NONE".equals(sender.proveedor())) {
                outbox.marcar(efectivo.idOutbox(), "ENVIADO", "simulado");
                registrarControlTrasEnvio(efectivo);
                enviados++;
                continue;
            }
            var tokens = dispositivos.listarActivos(efectivo.idUsuario(), sender.proveedor());
            if (tokens.isEmpty()) {
                outbox.marcar(efectivo.idOutbox(), "OMITIDO", "sin_tokens");
                continue;
            }
            boolean algunOk = false;
            boolean temporal = false;
            for (var t : tokens) {
                ResultadoEnvio r = sender.enviar(new MensajePush(
                        t.token(), efectivo.titulo(), efectivo.cuerpo(),
                        efectivo.destino() == null ? "BANDEJA" : efectivo.destino(),
                        efectivo.idAlerta(), efectivo.idNotificacion(), null, efectivo.categoria()));
                switch (r) {
                    case ENVIADO -> algunOk = true;
                    case TOKEN_INVALIDO -> dispositivos.desactivarPorToken(sender.proveedor(), t.token());
                    case ERROR_TEMPORAL -> temporal = true;
                    case OMITIDO -> { /* no-op */ }
                }
            }
            if (algunOk) {
                outbox.marcar(efectivo.idOutbox(), "ENVIADO", null);
                registrarControlTrasEnvio(efectivo);
                enviados++;
            } else if (temporal) {
                outbox.marcar(efectivo.idOutbox(), "ERROR", "temporal");
            } else {
                outbox.marcar(efectivo.idOutbox(), "OMITIDO", "sin_entrega");
            }
        }
        return enviados;
    }

    /** Alinea título/cuerpo al estado actual de la alerta antes del FCM. */
    private OutboxFila refrescarContenidoLicenciaSiAplica(OutboxFila f) {
        String estado = estadoAlerta(f.idAlerta());
        if (estado == null || estado.isBlank()) {
            return f;
        }
        String titulo = switch (estado) {
            case "PROXIMA" -> "Próximo vencimiento de tu licencia";
            case "PENDIENTE" -> "Licencia por vencer";
            case "VENCIDA" -> "Licencia vencida";
            default -> f.titulo();
        };
        String cuerpo = switch (estado) {
            case "PROXIMA" -> "Faltan 30 días o menos para el vencimiento de tu licencia de conducir.";
            case "PENDIENTE" -> "Corresponde renovar tu licencia de conducir.";
            case "VENCIDA" -> "Tu licencia de conducir está vencida.";
            default -> f.cuerpo();
        };
        if (titulo.equals(f.titulo()) && cuerpo.equals(f.cuerpo())) {
            return f;
        }
        outbox.actualizarContenido(f.idOutbox(), titulo, cuerpo, f.destino());
        return new OutboxFila(
                f.idOutbox(), f.idUsuario(), f.idAlerta(), f.idNotificacion(), f.categoria(),
                titulo, cuerpo, f.destino(), f.intentos(), f.claveIdempotencia());
    }

    private void registrarControlTrasEnvio(OutboxFila f) {
        String cat = f.categoria();
        if (!"MANTENIMIENTO".equals(cat) && !"SOAT".equals(cat) && !"LICENCIA".equals(cat)) {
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
                || clave.startsWith("SOAT:USR:") || clave.startsWith("KILOMETRAJE:USR:")
                || clave.startsWith("LICENCIA:USR:")) {
            return clave.contains(":VENCIDAS:") ? "RESUMEN_VENCIDAS" : "RESUMEN_CATEGORIA";
        }
        if (clave.endsWith(":INMEDIATO_KM")) {
            return "INMEDIATO_KM";
        }
        if (clave.endsWith(":HITO_SOAT")) {
            return "HITO_SOAT";
        }
        if (clave.endsWith(":RECORDATORIO")) {
            return "RECORDATORIO";
        }
        if (clave.endsWith(":ENTRADA_ESTADO")) {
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
     * No despachar si la alerta/aviso ya no es operativo.
     * Individual: id_alerta (MANT/SOAT/LICENCIA) o id_notificacion (KM).
     * Resumen: junction outbox_push_alerta y/o outbox_push_notificacion
     * (KM agrupado solo usa notificaciones; sin junction válido → omitir).
     */
    private boolean sigueVigenteParaEnvio(OutboxFila f) {
        if (f.idAlerta() != null) {
            return alertaOperativaParaPush(f.idAlerta());
        }
        if (f.idNotificacion() != null) {
            return notificacionOperativaParaPush(f.idNotificacion());
        }
        List<Long> idsAlerta = outbox.alertasDeOutbox(f.idOutbox());
        for (Long idAlerta : idsAlerta) {
            if (alertaOperativaParaPush(idAlerta)) {
                return true;
            }
        }
        List<Long> idsNotif = outbox.notificacionesDeOutbox(f.idOutbox());
        for (Long idNotif : idsNotif) {
            if (notificacionOperativaParaPush(idNotif)) {
                return true;
            }
        }
        // Junction vacío tras purga RF65 ≠ “válido” (H-P1-09).
        return false;
    }

    /**
     * MANT/SOAT: vehículo ACTIVO+VIGENTE. LICENCIA: sin vehículo; exige licencia ACTUAL
     * con recordatorio activo (renovada/HISTORICO → no envía).
     */
    private boolean alertaOperativaParaPush(long idAlerta) {
        Boolean ok = jdbc.query("""
                SELECT EXISTS (
                    SELECT 1
                    FROM mycar.alerta a
                    LEFT JOIN mycar.vehiculo v ON v.id_vehiculo = a.id_vehiculo
                    LEFT JOIN mycar.licencia l ON l.id_licencia = a.id_licencia
                    WHERE a.id_alerta = ?
                      AND a.estado IN ('PROXIMA', 'PENDIENTE', 'VENCIDA')
                      AND (
                        (a.categoria <> 'LICENCIA'
                          AND a.id_vehiculo IS NOT NULL
                          AND COALESCE(v.estado_registro, 'VIGENTE') = 'VIGENTE'
                          AND v.estado_vehiculo = 'ACTIVO')
                        OR
                        (a.categoria = 'LICENCIA'
                          AND a.id_vehiculo IS NULL
                          AND l.id_licencia IS NOT NULL
                          AND l.vigencia = 'ACTUAL'
                          AND COALESCE(l.recordatorio_activo, TRUE) = TRUE)
                      )
                )
                """, rs -> rs.next() && rs.getBoolean(1), idAlerta);
        return Boolean.TRUE.equals(ok);
    }

    private boolean notificacionOperativaParaPush(long idNotificacion) {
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
                """, rs -> rs.next() && rs.getBoolean(1), idNotificacion);
        return Boolean.TRUE.equals(ok);
    }

    private boolean rf48Permite(long usuario, String categoria) {
        preferencias.asegurarFila(usuario);
        var pref = preferencias.consultar(usuario).orElse(null);
        if (pref == null) {
            return false;
        }
        String permiso = pref.permisoDispositivo();
        // DENEGADO explícito bloquea. CONCEDIDO permite.
        // NO_SOLICITADO + al menos un token activo: el celular ya se registró → permitir a todos.
        if ("DENEGADO".equalsIgnoreCase(permiso)) {
            return false;
        }
        if (!"CONCEDIDO".equalsIgnoreCase(permiso)) {
            if (dispositivos.listarActivos(usuario, sender.proveedor()).isEmpty()) {
                return false;
            }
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
