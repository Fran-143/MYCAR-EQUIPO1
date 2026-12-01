package backend.monitoreo;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import ch.qos.logback.classic.Level;
import ch.qos.logback.classic.Logger;
import ch.qos.logback.classic.spi.ILoggingEvent;
import ch.qos.logback.core.read.ListAppender;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;

class OperacionCriticaLoggerTest {

    private ListAppender<ILoggingEvent> appender;

    @BeforeEach
    void preparar() {
        Logger logger = (Logger) LoggerFactory.getLogger("backend.monitoreo.operacion");
        appender = new ListAppender<>();
        appender.start();
        logger.addAppender(appender);
        logger.setLevel(Level.ALL);
        MDC.put("correlationId", "corr-test-1");
    }

    @AfterEach
    void limpiar() {
        MDC.clear();
        Logger logger = (Logger) LoggerFactory.getLogger("backend.monitoreo.operacion");
        logger.detachAppender(appender);
    }

    @Test
    void criticalUsaMarkerYNoFiltraSecretosEnMensaje() {
        OperacionCriticaLogger.critical(
                "autenticacion",
                "RF02",
                "probar crítico",
                "password=Secreto!",
                "usr-abc",
                OperacionCriticaLogger.Resultado.ANOMALIA);

        assertEquals(1, appender.list.size());
        ILoggingEvent ev = appender.list.get(0);
        assertEquals(Level.ERROR, ev.getLevel());
        assertTrue(ev.getMarkerList().stream().anyMatch(m -> "CRITICAL".equals(m.getName())));
        assertFalse(ev.getFormattedMessage().contains("Secreto"));
        assertTrue(ev.getFormattedMessage().contains("[REDACTED]"));
        assertEquals("CRITICAL", ev.getMDCPropertyMap().get("severity"));
        assertEquals("corr-test-1", MDC.get("correlationId"));
    }

    @Test
    void infoEstableceMdcOperacionSinPisarCorrelation() {
        OperacionCriticaLogger.info(
                "notificaciones",
                "RF46",
                "marcar notificación leída",
                "ok",
                "usr-1",
                OperacionCriticaLogger.Resultado.OK);

        ILoggingEvent ev = appender.list.get(0);
        assertEquals("RF46", ev.getMDCPropertyMap().get("rf"));
        assertEquals("marcar notificación leída", ev.getMDCPropertyMap().get("operacion"));
        assertEquals("OK", ev.getMDCPropertyMap().get("resultado"));
        assertEquals("corr-test-1", MDC.get("correlationId"));
    }
}