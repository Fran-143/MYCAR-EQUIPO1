package backend.observabilidad;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

import java.util.LinkedHashMap;
import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.boot.availability.ApplicationAvailability;
import org.springframework.boot.availability.LivenessState;
import org.springframework.boot.availability.ReadinessState;

class ObservabilidadResumenServiceTest {

    @Test
    void resumenAgregaContadoresSinPii() {
        OutboxMetricasDao dao = mock(OutboxMetricasDao.class);
        Map<String, Long> estados = new LinkedHashMap<>();
        estados.put("PENDIENTE", 3L);
        estados.put("ENVIADO", 10L);
        estados.put("ERROR", 1L);
        estados.put("OMITIDO", 2L);
        when(dao.contarPorEstado()).thenReturn(estados);

        ApplicationAvailability availability = mock(ApplicationAvailability.class);
        when(availability.getLivenessState()).thenReturn(LivenessState.CORRECT);
        when(availability.getReadinessState()).thenReturn(ReadinessState.ACCEPTING_TRAFFIC);

        ObservabilidadProperties props = new ObservabilidadProperties();
        props.setLogsEstructurados(true);

        Map<String, Object> r = new ObservabilidadResumenService(dao, availability, props).resumen();
        assertEquals("mycar-backend", r.get("servicio"));
        assertEquals("UP", r.get("liveness"));
        assertEquals(1L, r.get("fallosPushOutboxError"));
        @SuppressWarnings("unchecked")
        Map<String, Long> outbox = (Map<String, Long>) r.get("outbox");
        assertEquals(3L, outbox.get("PENDIENTE"));
        assertTrue(String.valueOf(r.get("nota")).contains("Solo lectura"));
    }
}
