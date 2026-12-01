package backend.monitoreo;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.stream.Stream;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;

class LogSanitizerTest {

    @Test
    void redactaCredencialesTokensYJwt() {
        String raw = "password=Sup3rS3cret jwt=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.sig "
                + "Bearer abc.def.ghi refresh_token=abcdefghijklmnopqrstuvwxyz123456";
        String limpio = LogSanitizer.sanitizar(raw);
        assertFalse(limpio.contains("Sup3rS3cret"));
        assertFalse(limpio.contains("eyJhbGci"));
        assertTrue(limpio.contains("[REDACTED]"));
    }

    @Test
    void enmascaraCorreoYPlaca() {
        String limpio = LogSanitizer.sanitizar("usuario ana.garcia@mycar.pe placa ABC-123");
        assertTrue(limpio.contains("a***@mycar.pe"));
        assertFalse(limpio.contains("ABC-123"));
        assertTrue(limpio.contains("[REDACTED]"));
    }

    @Test
    void redactaOtpYUrlFirmada() {
        String limpio = LogSanitizer.sanitizar(
                "OTP: 654321 https://s3.example/doc?X-Amz-Signature=deadbeef");
        assertFalse(limpio.contains("654321"));
        assertFalse(limpio.contains("deadbeef"));
    }

    @Test
    void nullYVacioSinCambio() {
        assertEquals(null, LogSanitizer.sanitizar(null));
        assertEquals("", LogSanitizer.sanitizar(""));
    }

  /**
     * Catálogo de patrones sensibles que {@link LogSanitizer} debe neutralizar antes de escribir logs.
     * Cada fila documenta categoría, muestra de entrada y fragmento que no debe persistir en claro.
     */
    @ParameterizedTest(name = "{0}")
    @MethodSource("muestrasPatronesSensibles")
    void rechazaPatronesSensiblesDocumentados(String categoria, String entrada, String prohibido) {
        String limpio = LogSanitizer.sanitizar(entrada);
        assertFalse(limpio.contains(prohibido), categoria + " no redactado");
        assertTrue(limpio.contains("[REDACTED]"), categoria + " sin marcador");
    }

    static Stream<Arguments> muestrasPatronesSensibles() {
        return Stream.of(
                Arguments.of("password", "password=MiClaveSegura", "MiClaveSegura"),
                Arguments.of("otp", "OTP: 445566", "445566"),
                Arguments.of("jwt", "token=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.abcdef", "eyJhbGci"),
                Arguments.of("bearer", "Authorization Bearer abc.def.ghi", "abc.def"),
                Arguments.of("refresh_token", "refresh_token=abcdefghijklmnopqrstuvwxyz1234567890", "abcdefghij"));
    }
}