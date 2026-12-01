package backend.monitoreo;

import java.util.LinkedHashMap;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.slf4j.Marker;
import org.slf4j.MarkerFactory;

/**
 * Helper de logging estructurado para operaciones críticas (campos en MDC + mensaje saneado).
 */
public final class OperacionCriticaLogger {

    public static final Marker CRITICAL = MarkerFactory.getMarker("CRITICAL");

    public enum Severidad {
        INFO,
        WARN,
        ERROR,
        CRITICAL
    }

    public enum Resultado {
        OK,
        FALLO,
        ANOMALIA
    }

    private static final Logger LOG = LoggerFactory.getLogger("backend.monitoreo.operacion");

    private OperacionCriticaLogger() {}

    public static void info(
            String modulo, String rf, String operacion, String mensaje, String identificador, Resultado resultado) {
        emitir(Severidad.INFO, modulo, rf, operacion, mensaje, identificador, resultado);
    }

    public static void warn(
            String modulo, String rf, String operacion, String mensaje, String identificador, Resultado resultado) {
        emitir(Severidad.WARN, modulo, rf, operacion, mensaje, identificador, resultado);
    }

    public static void error(
            String modulo, String rf, String operacion, String mensaje, String identificador, Resultado resultado) {
        emitir(Severidad.ERROR, modulo, rf, operacion, mensaje, identificador, resultado);
    }

    public static void critical(
            String modulo, String rf, String operacion, String mensaje, String identificador, Resultado resultado) {
        emitir(Severidad.CRITICAL, modulo, rf, operacion, mensaje, identificador, resultado);
    }

    static void emitir(
            Severidad severidad,
            String modulo,
            String rf,
            String operacion,
            String mensaje,
            String identificador,
            Resultado resultado) {
        String mensajeLimpio = LogSanitizer.sanitizar(mensaje);
        Map<String, String> previos = capturarYEstablecer(modulo, rf, operacion, identificador, resultado, severidad);
        try {
            switch (severidad) {
                case INFO -> LOG.info(mensajeLimpio);
                case WARN -> LOG.warn(mensajeLimpio);
                case ERROR -> LOG.error(mensajeLimpio);
                case CRITICAL -> LOG.error(CRITICAL, mensajeLimpio);
                default -> LOG.info(mensajeLimpio);
            }
        } finally {
            restaurar(previos);
        }
    }

    private static Map<String, String> capturarYEstablecer(
            String modulo,
            String rf,
            String operacion,
            String identificador,
            Resultado resultado,
            Severidad severidad) {
        String[] keys = {"modulo", "rf", "operacion", "identificador", "resultado", "severity"};
        Map<String, String> previos = new LinkedHashMap<>();
        for (String key : keys) {
            previos.put(key, MDC.get(key));
        }
        poner("modulo", modulo);
        poner("rf", rf);
        poner("operacion", operacion);
        poner("identificador", LogSanitizer.sanitizar(identificador));
        poner("resultado", resultado == null ? null : resultado.name());
        poner("severity", severidad.name());
        return previos;
    }

    private static void poner(String key, String value) {
        if (value == null || value.isBlank()) {
            MDC.remove(key);
        } else {
            MDC.put(key, value);
        }
    }

    private static void restaurar(Map<String, String> previos) {
        for (var e : previos.entrySet()) {
            if (e.getValue() == null) {
                MDC.remove(e.getKey());
            } else {
                MDC.put(e.getKey(), e.getValue());
            }
        }
    }
}