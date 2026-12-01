package backend.monitoreo;

import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Redacción de datos sensibles antes de escribir en logs (defensa en profundidad).
 */
public final class LogSanitizer {

    private static final String REDACTED = "[REDACTED]";

    private static final Pattern JWT =
            Pattern.compile("eyJ[A-Za-z0-9_-]*\\.[A-Za-z0-9_-]+\\.[A-Za-z0-9_-]+");
    private static final Pattern BEARER =
            Pattern.compile("(?i)(Bearer\\s+)[A-Za-z0-9._~+/-]+=*");
    private static final Pattern REFRESH_TOKEN =
            Pattern.compile("(?i)(refresh[_-]?token|renovacion)(\\s*[=:]\\s*)[A-Za-z0-9_-]{20,}");
    private static final Pattern FCM_TOKEN =
            Pattern.compile("(?i)(fcm[_-]?token|device[_-]?token)(\\s*[=:]\\s*)[A-Za-z0-9_:.-]{80,}");
    private static final Pattern SECRET_KV =
            Pattern.compile(
                    "(?i)(password|contrasena|contraseña|passwd|secret|api[_-]?key|client[_-]?secret|otp|codigo"
                            + "|código|token)(\\s*[=:]\\s*)[^\\s,\"'}]+");
    private static final Pattern OTP_CONTEXT = Pattern.compile("(?i)\\b(otp|código|codigo)([\\s:=-]+)\\d{4,8}\\b");
    private static final Pattern EMAIL =
            Pattern.compile("(?i)([a-z0-9._%+-])[a-z0-9._%+-]*@([a-z0-9.-]+\\.[a-z]{2,})");
    private static final Pattern DOC_NUMBER =
            Pattern.compile("(?i)(dni|documento|doc[_-]?id|numero[_-]?documento)(\\s*[=:]\\s*)\\d{6,12}");
    private static final Pattern PAYMENT_CARD = Pattern.compile("\\b\\d{13,19}\\b");
    private static final Pattern VIN = Pattern.compile("\\b[A-HJ-NPR-Z0-9]{17}\\b");
    private static final Pattern PLATE =
            Pattern.compile("\\b[A-Z]{3}-?\\d{3}\\b|\\b[A-Z]\\d[A-Z]-\\d{3}\\b");
    private static final Pattern SIGNED_URL =
            Pattern.compile(
                    "(?i)https?://[^\\s\"']+(\\?[^\\s\"']*(X-Amz-Signature|X-Amz-Credential|Signature=|token=)[^\\s\"']*)");

    private LogSanitizer() {}

  public static String sanitizar(String raw) {
        if (raw == null || raw.isEmpty()) {
            return raw;
        }
        String s = raw;
        s = JWT.matcher(s).replaceAll(REDACTED);
        s = BEARER.matcher(s).replaceAll("$1" + REDACTED);
        s = REFRESH_TOKEN.matcher(s).replaceAll("$1$2" + REDACTED);
        s = FCM_TOKEN.matcher(s).replaceAll("$1$2" + REDACTED);
        s = SECRET_KV.matcher(s).replaceAll("$1$2" + REDACTED);
        s = DOC_NUMBER.matcher(s).replaceAll("$1$2" + REDACTED);
        s = SIGNED_URL.matcher(s).replaceAll(REDACTED);
        s = PAYMENT_CARD.matcher(s).replaceAll(REDACTED);
        s = VIN.matcher(s).replaceAll(REDACTED);
        s = PLATE.matcher(s).replaceAll(REDACTED);
        s = maskEmails(s);
        s = OTP_CONTEXT.matcher(s).replaceAll("$1$2" + REDACTED);
        return s;
    }

    private static String maskEmails(String s) {
        Matcher m = EMAIL.matcher(s);
        StringBuilder out = new StringBuilder();
        while (m.find()) {
            m.appendReplacement(out, m.group(1) + "***@" + m.group(2));
        }
        m.appendTail(out);
        return out.toString();
    }
}