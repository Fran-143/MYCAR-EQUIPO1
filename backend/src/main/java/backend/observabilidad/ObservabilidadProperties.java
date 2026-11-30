package backend.observabilidad;

import org.springframework.boot.context.properties.ConfigurationProperties;

@ConfigurationProperties(prefix = "mycar.observabilidad")
public class ObservabilidadProperties {
    /** Activa filtro de correlationId (MDC). */
    private boolean correlationFilter = false;
    /** Marca documental; el formato JSON lo controla logging.structured.format.console. */
    private boolean logsEstructurados = false;

    public boolean isCorrelationFilter() {
        return correlationFilter;
    }

    public void setCorrelationFilter(boolean correlationFilter) {
        this.correlationFilter = correlationFilter;
    }

    public boolean isLogsEstructurados() {
        return logsEstructurados;
    }

    public void setLogsEstructurados(boolean logsEstructurados) {
        this.logsEstructurados = logsEstructurados;
    }
}
