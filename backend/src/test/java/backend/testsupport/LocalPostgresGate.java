package backend.testsupport;

import java.net.InetSocketAddress;
import java.net.Socket;

/**
 * Condición JUnit 5 (@EnabledIf) para pruebas que requieren PostgreSQL local.
 * Evita Error de ApplicationContext cuando el puerto 5432 no acepta conexiones.
 */
public final class LocalPostgresGate {
    private LocalPostgresGate() {}

    public static boolean available() {
        try (Socket socket = new Socket()) {
            socket.connect(new InetSocketAddress("127.0.0.1", 5432), 400);
            return true;
        } catch (Exception ignored) {
            return false;
        }
    }
}
