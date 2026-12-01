package backend.monitoreo;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashSet;
import java.util.Set;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;

/**
 * Evidencia controlada de severidades INFO/WARN/ERROR/CRITICAL y campos MDC mínimos.
 * No provoca fallos de producción.
 */
class MonitoreoCoberturaOperacionesTest {

    @Test
    void emiteInfoWarnErrorYCriticalConCamposMinimosSinSecretos() {
        Logger log = (Logger) LoggerFactory.getLogger("backend.monitoreo.operacion");
        ListAppender<ILoggingEvent> appender = new ListAppender<>();
        appender.start();
        log.addAppender(appender);
        try {
            OperacionCriticaLogger.info("pruebas", "RF00", "verificar cobertura",
                    "Operación OK de control", IdentificadorMonitoreo.deProceso("cobertura"),
                    OperacionCriticaLogger.Resultado.OK);
            OperacionCriticaLogger.warn("pruebas", "RF00", "verificar cobertura",
                    "Condición anómala recuperable", IdentificadorMonitoreo.deProceso("cobertura"),
                    OperacionCriticaLogger.Resultado.ANOMALIA);
            OperacionCriticaLogger.error("pruebas", "RF00", "verificar cobertura",
                    "Fallo de operación controlado", IdentificadorMonitoreo.deProceso("cobertura"),
                    OperacionCriticaLogger.Resultado.FALLO);
            OperacionCriticaLogger.critical("pruebas", "RF00", "verificar cobertura",
                    "Situación crítica controlada", IdentificadorMonitoreo.deProceso("cobertura"),
                    OperacionCriticaLogger.Resultado.FALLO);

            assertTrue(appender.list.size() >= 4);
            boolean critical = appender.list.stream()
                    .anyMatch(e -> e.getMarkerList() != null
                            && e.getMarkerList().stream()
                            .anyMatch(m -> "CRITICAL".equals(m.getName())));
            assertTrue(critical, "Debe existir marcador CRITICAL");

            String joined = appender.list.stream()
                    .map(ILoggingEvent::getFormattedMessage)
                    .collect(Collectors.joining("\n"));
            assertFalse(joined.toLowerCase().contains("password"));
            assertFalse(joined.contains("eyJ"));
            assertFalse(joined.matches("(?s).*\\b\\d{8}\\b.*")); // no DNI típico
        } finally {
            log.detachAppender(appender);
            MDC.clear();
        }
    }

    @Test
    void codigoFuenteContieneLoggerEnModulosCriticos() throws Exception {
        Path root = Path.of("src/main/java/backend");
        Set<String> hits = new LinkedHashSet<>();
        try (Stream<Path> walk = Files.walk(root)) {
            walk.filter(p -> p.toString().endsWith(".java")).forEach(p -> {
                try {
                    String text = Files.readString(p, StandardCharsets.UTF_8);
                    if (text.contains("OperacionCriticaLogger.")) {
                        hits.add(root.relativize(p).toString().replace('\\', '/'));
                    }
                } catch (Exception ignored) {
                }
            });
        }
        assertTrue(hits.size() >= 35, "Se esperan >=35 clases instrumentadas, hay " + hits.size());
        assertTrue(hits.stream().anyMatch(s -> s.contains("SessionAuthentication")));
        assertTrue(hits.stream().anyMatch(s -> s.contains("OutboxPushService")));
        assertTrue(hits.stream().anyMatch(s -> s.contains("NotificacionInternaService")));
        assertTrue(hits.stream().anyMatch(s -> s.contains("EvaluacionProgramadaAlertasService")));
    }
}
