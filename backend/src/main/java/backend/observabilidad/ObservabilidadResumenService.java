package backend.observabilidad;

import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.boot.availability.ApplicationAvailability;
import org.springframework.boot.availability.LivenessState;
import org.springframework.boot.availability.ReadinessState;
import org.springframework.stereotype.Service;

@Service
public class ObservabilidadResumenService {
    private static final Logger log = LoggerFactory.getLogger(ObservabilidadResumenService.class);

    private final OutboxMetricasDao outbox;
    private final ApplicationAvailability availability;
    private final ObservabilidadProperties props;

    public ObservabilidadResumenService(
            OutboxMetricasDao outbox,
            ApplicationAvailability availability,
            ObservabilidadProperties props) {
        this.outbox = outbox;
        this.availability = availability;
        this.props = props;
    }

    public Map<String, Object> resumen() {
        MDC.put("eventType", "observabilidad.resumen");
        MDC.put("component", "observabilidad");
        try {
            Map<String, Long> outboxEstados = outbox.contarPorEstado();
            long erroresFcmProxy = outboxEstados.getOrDefault("ERROR", 0L);

            Map<String, Object> body = new LinkedHashMap<>();
            body.put("servicio", "mycar-backend");
            body.put("timestampUtc", Instant.now().toString());
            body.put("liveness", availability.getLivenessState() == LivenessState.CORRECT ? "UP" : "DOWN");
            body.put("readiness", availability.getReadinessState() == ReadinessState.ACCEPTING_TRAFFIC ? "UP" : "DOWN");
            body.put("outbox", outboxEstados);
            body.put("fallosPushOutboxError", erroresFcmProxy);
            body.put("logsEstructuradosConfig", props.isLogsEstructurados());
            body.put("nota", "Solo lectura. Sin PII ni secretos. Contadores agregados.");
            log.info("observabilidad.resumen ok outboxPendiente={} outboxError={}",
                    outboxEstados.getOrDefault("PENDIENTE", 0L),
                    outboxEstados.getOrDefault("ERROR", 0L));
            return body;
        } finally {
            MDC.remove("eventType");
            MDC.remove("component");
        }
    }
}
