package backend.registro;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.autoconfigure.web.servlet.MockMvcPrint;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;

import java.time.LocalDate;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.Callable;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/**
 * Contrato HTTP aprobado: POST /api/v1/auth/registro → 410 (requiere OTP/verificación).
 * El servicio {@link RegisterAccount} sigue disponible para fixtures; el alta pública usa
 * /api/v1/auth/registro/verificacion/*. No se reabre el bypass directo.
 */
@EnabledIfEnvironmentVariable(named="MYCAR_RF01_TEST_URL",matches="jdbc:postgresql://127\\.0\\.0\\.1:[0-9]+/mycar_rf01_test_[a-z0-9_]+")
@SpringBootTest(properties={"spring.config.import=optional:classpath:rf01-no-local-env.properties",
        "mycar.registro.privacidad.version-vigente=FIXTURE-NO-LEGAL",
        "logging.level.org.springframework.security=ERROR"})
@AutoConfigureMockMvc(print = MockMvcPrint.NONE)
class RegistrationIntegrationTest {
    @DynamicPropertySource
    static void database(DynamicPropertyRegistry props) {
        String url=System.getenv("MYCAR_RF01_TEST_URL");
        if(url==null || !url.matches("jdbc:postgresql://127\\.0\\.0\\.1:[0-9]+/mycar_rf01_test_[a-z0-9_]+"))
            throw new IllegalStateException("Solo PostgreSQL desechable de RF01.");
        props.add("spring.datasource.url",()->url);
        props.add("spring.datasource.username",()->System.getenv("MYCAR_RF01_TEST_USER"));
        props.add("spring.datasource.password",()->System.getenv("MYCAR_RF01_TEST_PASSWORD"));
    }

    @Autowired MockMvc mvc;
    @Autowired JdbcTemplate jdbc;
    @Autowired ObjectMapper json;
    @Autowired RegisterAccount register;
    @Autowired PasswordEncoder encoder;

    @BeforeEach void resetOnlyDisposableDatabase() {
        assertTrue(jdbc.queryForObject("SELECT current_database()",String.class).startsWith("mycar_rf01_test_"));
        for(String table: new String[]{"preferencia_notificacion","config_recordatorio_km_usuario","suscripcion","usuario"})
            jdbc.update("DELETE FROM mycar."+table);
        jdbc.update("UPDATE mycar.plan SET activo=TRUE WHERE codigo='FREE'");
    }

    Map<String,Object> body(String email) {
        Map<String,Object> b=new HashMap<>();
        b.put("nombre","  Ana   María  "); b.put("apellido","D'Ávila"); b.put("correo",email);
        b.put("fechaNacimiento","1995-01-01"); b.put("contrasena","ClaveSegura1!");
        b.put("confirmacionContrasena","ClaveSegura1!");
        b.put("consentimientoPrivacidad",Map.of("aceptado",true,"version","FIXTURE-NO-LEGAL"));
        return b;
    }

    @Test void directHttpRegisterRequiresOtpAndWritesNothing() throws Exception {
        mvc.perform(post("/api/v1/auth/registro").contentType("application/json")
                .content(json.writeValueAsBytes(body("  Elsa.Test+Curso@Example.COM  "))))
                .andExpect(status().isGone())
                .andExpect(jsonPath("$.codigo").value("REGISTRO_REQUIERE_VERIFICACION"));
        assertNoAccounts();
    }

    @Test void serviceRegisterStillCreatesFreeAccountWithArgon2() {
        register.register(RegistrationValidatorTest.command("Ana",LocalDate.of(1995,1,1),"ClaveSegura1!"));
        var user=jdbc.queryForMap("SELECT * FROM mycar.usuario");
        assertEquals("ACTIVA",user.get("estado_cuenta"));
        assertEquals("USUARIO",user.get("codigo_rol"));
        String hash=(String)user.get("password_hash");
        assertTrue(hash.startsWith("$argon2id$"));
        assertTrue(encoder.matches("ClaveSegura1!",hash));
        assertEquals("FREE:ACTIVA",jdbc.queryForObject(
                "SELECT p.codigo||':'||s.estado FROM mycar.suscripcion s JOIN mycar.plan p USING(id_plan) WHERE s.fin_utc IS NULL",
                String.class));
        assertEquals(0,jdbc.queryForObject("SELECT count(*) FROM mycar.sesion",Integer.class));
    }

    @Test void simultaneousSameEmailCreatesExactlyOneCompleteAccount() throws Exception {
        var barrier=new CyclicBarrier(2);
        try(var pool=Executors.newFixedThreadPool(2)) {
            Callable<String> attempt=()-> {
                barrier.await(10,TimeUnit.SECONDS);
                try {register.register(RegistrationValidatorTest.command("Ana",LocalDate.of(1995,1,1),"ClaveSegura1!"));return "created";}
                catch(RegistrationException ex){return ex.reason().name();}
            };
            var a=pool.submit(attempt); var b=pool.submit(attempt);
            assertEquals(java.util.Set.of("created","EMAIL_UNAVAILABLE"),java.util.Set.of(a.get(30,TimeUnit.SECONDS),b.get(30,TimeUnit.SECONDS)));
        }
        for(String table:new String[]{"usuario","suscripcion","preferencia_notificacion","config_recordatorio_km_usuario"})
            assertEquals(1,jdbc.queryForObject("SELECT count(*) FROM mycar."+table,Integer.class));
    }

    @Test void unrelatedRoutesRemainProtectedAndHealthIsPublic() throws Exception {
        mvc.perform(get("/actuator/health")).andExpect(status().isOk());
        mvc.perform(get("/ruta-no-autorizada")).andExpect(status().isForbidden());
    }

    private void assertNoAccounts() {
        for(String table:new String[]{"usuario","suscripcion","preferencia_notificacion","config_recordatorio_km_usuario"})
            assertEquals(0,jdbc.queryForObject("SELECT count(*) FROM mycar."+table,Integer.class));
    }
}
