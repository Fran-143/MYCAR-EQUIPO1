package backend.observabilidad;

import static org.hamcrest.Matchers.containsString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import backend.alertas.seguridad.CronSecretAuthenticator;
import backend.alertas.seguridad.CronSecretFilter;
import backend.alertas.seguridad.CronSecretProperties;
import java.util.LinkedHashMap;
import java.util.Map;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

class ObservabilidadResumenControllerAuthTest {
    MockMvc mvc;
    ObservabilidadResumenService service;
    CronSecretProperties props;

    @BeforeEach
    void preparar() {
        service = mock(ObservabilidadResumenService.class);
        props = new CronSecretProperties();
        props.setSecret("cron-test-secret");
        mvc = MockMvcBuilders.standaloneSetup(new ObservabilidadResumenController(service))
                .addFilters(new CronSecretFilter(new CronSecretAuthenticator(props)))
                .build();
    }

    @Test
    void sinSecretoRechaza401() throws Exception {
        mvc.perform(get("/api/v1/interno/observabilidad/resumen"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.codigo").value("CRON_NO_AUTORIZADO"));
    }

    @Test
    void secretoInvalidoRechaza401() throws Exception {
        mvc.perform(get("/api/v1/interno/observabilidad/resumen")
                        .header("X-MyCar-Cron-Secret", "incorrecto"))
                .andExpect(status().isUnauthorized());
    }

    @Test
    void secretoValidoDevuelveSoloAgregadosSinPii() throws Exception {
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("servicio", "mycar-backend");
        body.put("outbox", Map.of("PENDIENTE", 2L, "ERROR", 0L, "ENVIADO", 5L, "OMITIDO", 1L));
        body.put("fallosPushOutboxError", 0L);
        body.put("nota", "Solo lectura. Sin PII ni secretos. Contadores agregados.");
        when(service.resumen()).thenReturn(body);

        mvc.perform(get("/api/v1/interno/observabilidad/resumen")
                        .header("X-MyCar-Cron-Secret", "cron-test-secret"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.servicio").value("mycar-backend"))
                .andExpect(jsonPath("$.outbox.PENDIENTE").value(2))
                .andExpect(jsonPath("$.nota", containsString("Solo lectura")))
                .andExpect(jsonPath("$.token").doesNotExist())
                .andExpect(jsonPath("$.otp").doesNotExist())
                .andExpect(jsonPath("$.password").doesNotExist())
                .andExpect(jsonPath("$.jwt").doesNotExist())
                .andExpect(jsonPath("$.fcmToken").doesNotExist())
                .andExpect(jsonPath("$.correo").doesNotExist());
    }
}
