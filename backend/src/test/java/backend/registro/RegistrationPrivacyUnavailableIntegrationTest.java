package backend.registro;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.MockMvcPrint;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDate;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@EnabledIfEnvironmentVariable(named="MYCAR_RF01_TEST_URL",matches="jdbc:postgresql://127\\.0\\.0\\.1:[0-9]+/mycar_rf01_test_[a-z0-9_]+")
@SpringBootTest(properties={"spring.config.import=optional:classpath:rf01-no-local-env.properties",
        "mycar.registro.privacidad.version-vigente=", "logging.level.org.springframework.security=ERROR"})
@AutoConfigureMockMvc(print = MockMvcPrint.NONE)
class RegistrationPrivacyUnavailableIntegrationTest {
    @DynamicPropertySource static void database(DynamicPropertyRegistry props) {RegistrationIntegrationTest.database(props);}
    @Autowired MockMvc mvc;
    @Autowired JdbcTemplate jdbc;
    @Autowired RegisterAccount register;

    @Test void legacyPostRegistroStillReturnsGoneWhenPrivacyUnavailable() throws Exception {
        int before=jdbc.queryForObject("SELECT count(*) FROM mycar.usuario",Integer.class);
        mvc.perform(post("/api/v1/auth/registro").contentType("application/json").content("""
                {"nombre":"Ana","apellido":"Pérez","correo":"sin-politica@example.com",
                 "fechaNacimiento":"1995-01-01","contrasena":"ClaveSegura1!",
                 "confirmacionContrasena":"ClaveSegura1!",
                 "consentimientoPrivacidad":{"aceptado":true,"version":"FIXTURE-NO-LEGAL"}}
                """))
                .andExpect(status().isGone())
                .andExpect(jsonPath("$.codigo").value("REGISTRO_REQUIERE_VERIFICACION"));
        assertEquals(before,jdbc.queryForObject("SELECT count(*) FROM mycar.usuario",Integer.class));
    }

    @Test void absentLegalConfigurationRejectsServiceLayerAndWritesNothing() {
        int before=jdbc.queryForObject("SELECT count(*) FROM mycar.usuario",Integer.class);
        var cmd=new RegistrationCommand("Ana","Pérez","sin-politica@example.com",LocalDate.of(1995,1,1),
                "ClaveSegura1!","ClaveSegura1!",true,"FIXTURE-NO-LEGAL");
        assertEquals(RegistrationException.Reason.REGISTRATION_UNAVAILABLE,
                assertThrows(RegistrationException.class,()->register.register(cmd)).reason());
        assertEquals(before,jdbc.queryForObject("SELECT count(*) FROM mycar.usuario",Integer.class));
    }
}