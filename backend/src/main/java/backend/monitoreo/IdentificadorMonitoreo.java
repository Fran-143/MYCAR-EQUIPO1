package backend.monitoreo;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Locale;

/** Pseudonimización estable para trazas sin exponer identificadores directos. */
public final class IdentificadorMonitoreo {

    private IdentificadorMonitoreo() {}

    public static String deUsuario(long userId) {
        if (userId <= 0) {
            return "usr-desconocido";
        }
        return "usr-" + truncarHash("u:" + userId);
    }

    public static String deProceso(String proceso) {
        if (proceso == null || proceso.isBlank()) {
            return "proc-desconocido";
        }
        return "proc-" + truncarHash(proceso.trim().toLowerCase(Locale.ROOT));
    }

    public static String deEntidad(String prefijo, long id) {
        if (id <= 0) {
            return prefijo + "-desconocido";
        }
        return prefijo + "-" + Long.toUnsignedString(id, 36);
    }

    private static String truncarHash(String material) {
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256")
                    .digest(material.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest, 0, 6);
        } catch (NoSuchAlgorithmException e) {
            return Integer.toHexString(material.hashCode());
        }
    }
}