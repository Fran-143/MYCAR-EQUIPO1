package backend.recuperacion;

import backend.cuentas.RestriccionRecuperacionService;
import backend.cuentas.SesionRevocacion;
import backend.localtest.SimulatedMailInbox;
import backend.registro.RegistrationValidator;
import backend.registro.verificacion.DevMailGateway;
import backend.registro.verificacion.MailGateway;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;

@Service
public class RecoverPassword {
    private static final Logger log = LoggerFactory.getLogger(RecoverPassword.class);
    private static final Duration TTL = Duration.ofMinutes(15);
    private static final Duration RESEND_COOLDOWN = Duration.ofSeconds(60);
    private static final int MAX_FAILURES = 5;
    private final RecoveryStore store;
    private final PasswordEncoder passwords;
    private final MailGateway mail;
    private final ObjectProvider<DevMailGateway> devMail;
    private final ObjectProvider<SimulatedMailInbox> inbox;
    private final boolean desarrollo;
    private final RestriccionRecuperacionService restriccion;
    private final SesionRevocacion sesiones;
    private final SecureRandom random = new SecureRandom();
    /** Códigos de desarrollo indexados por correo normalizado (solo perfil local/dev). */
    private final ConcurrentHashMap<String, String> lastDevCodes = new ConcurrentHashMap<>();

    public RecoverPassword(RecoveryStore store,
            @Qualifier("registrationPasswordEncoder") PasswordEncoder passwords,
            MailGateway mail,
            ObjectProvider<DevMailGateway> devMail,
            ObjectProvider<SimulatedMailInbox> inbox,
            RestriccionRecuperacionService restriccion,
            SesionRevocacion sesiones,
            @Value("${mycar.recuperacion.desarrollo:false}") boolean desarrollo) {
        this.store = store;
        this.passwords = passwords;
        this.mail = mail;
        this.devMail = devMail;
        this.inbox = inbox;
        this.restriccion = restriccion;
        this.sesiones = sesiones;
        this.desarrollo = desarrollo;
    }

    public record EmitResult(String resultado, String codigoDesarrollo) { }

    @Transactional
    public EmitResult emit(String correoRaw) {
        String correo = requireEmail(correoRaw);
        var account = store.findByEmail(correo);
        if (account.isEmpty()) {
            throw RecoveryException.validation(Map.of("correo",
                    "No hay una cuenta registrada con ese correo."));
        }
        if (!"ACTIVA".equals(account.get().estadoCuenta())) {
            throw RecoveryException.validation(Map.of("correo",
                    "La cuenta no está activa. No se puede recuperar la contraseña."));
        }
        Instant now = store.now();
        // RF03 Elsa: límites progresivos persistidos (no impiden login).
        restriccion.registrarSolicitudOBloquear(account.get().userId(), correo, now, "emit");
        var latest = store.findLatest(account.get().userId());
        if (latest.isPresent() && latest.get().createdAt() != null
                && now.isBefore(latest.get().createdAt().plus(RESEND_COOLDOWN))) {
            throw RecoveryException.validation(Map.of("correo",
                    "Espera un minuto antes de solicitar otro código."));
        }
        store.invalidateActive(account.get().userId());
        String code = generateCode();
        long codeId = store.insertCode(account.get().userId(), hash(code), now.plus(TTL), now);
        MailGateway.Outcome outcome;
        try {
            outcome = mail.send(new MailGateway.Message(
                    correo, code, "rf03/" + account.get().userId() + "/" + now.toEpochMilli()));
            if (outcome == null) {
                outcome = new MailGateway.Uncertain();
            }
        } catch (RuntimeException ex) {
            log.warn("recuperacion.emit mail_excepcion type={}", ex.getClass().getSimpleName());
            outcome = new MailGateway.Uncertain();
        }
        // Solo rechazo definitivo invalida el OTP. Uncertain (timeout/5xx Brevo) mantiene el código
        // como en registro RF01: el correo puede llegar; el usuario puede verificar o reenviar.
        if (outcome instanceof MailGateway.Rejected rejected && rejected.definitivelyNeverAccepted()) {
            store.markInvalidated(codeId);
            log.warn("recuperacion.emit mail_rechazado");
            throw RecoveryException.mailUnavailable();
        }
        if (outcome instanceof MailGateway.Accepted accepted) {
            log.info("recuperacion.emit mail_aceptado providerIdLen={}",
                    accepted.providerId() == null ? 0 : accepted.providerId().length());
        } else {
            log.warn("recuperacion.emit mail_incierto outcome={} codeKept=true",
                    outcome.getClass().getSimpleName());
        }
        String debug = null;
        if (desarrollo) {
            lastDevCodes.put(correo, code);
            debug = code;
            DevMailGateway gateway = devMail.getIfAvailable();
            if (gateway != null) {
                gateway.send(new MailGateway.Message(correo, code, "rf03/" + account.get().userId()));
            }
        }
        SimulatedMailInbox bandeja = inbox.getIfAvailable();
        if (bandeja != null && bandeja.enabled()) {
            bandeja.registrar(
                    correo,
                    "RECUPERAR_CONTRASENA",
                    "MyCar — Código de recuperación de contraseña",
                    "Usa este código de un solo uso para restablecer tu contraseña.",
                    code,
                    "RECUPERAR_CONTRASENA",
                    account.get().userId(),
                    now,
                    now.plus(TTL));
        }
        return new EmitResult("CODIGO_ENVIADO_SI_APLICA", debug);
    }

    @Transactional
    public void verify(String correoRaw, String codigo) {
        String correo = requireEmail(correoRaw);
        if (codigo == null || !codigo.matches("\\d{6}")) {
            throw RecoveryException.validation(Map.of("codigo", "Ingresa el código de 6 dígitos."));
        }
        var account = store.findByEmail(correo).orElseThrow(RecoveryException::invalidCode);
        if (!"ACTIVA".equals(account.estadoCuenta())) throw RecoveryException.invalidCode();
        Instant now = store.now();
        var row = store.lockLatestActive(account.userId()).orElseThrow(RecoveryException::invalidCode);
        if (!now.isBefore(row.expiresAt())) {
            store.markInvalidated(row.id());
            throw RecoveryException.expired();
        }
        if (row.failures() >= MAX_FAILURES) {
            store.markInvalidated(row.id());
            throw RecoveryException.invalidCode();
        }
        if (!constantTimeEquals(row.codeHash(), hash(codigo))) {
            store.incrementFailures(row.id());
            throw RecoveryException.invalidCode();
        }
        // Verificación exitosa: el código sigue ACTIVO hasta restablecer (no reutilizable tras consumo).
    }

    @Transactional
    public void resetPassword(String correoRaw, String codigo, String nueva, String confirmacion) {
        verify(correoRaw, codigo);
        Map<String, String> errors = new LinkedHashMap<>();
        if (!RegistrationValidator.isValidPassword(nueva)) {
            errors.put("nuevaContrasena",
                    "Usa 8–64 caracteres con mayúscula, minúscula, dígito y especial, sin espacios.");
        }
        if (nueva == null || confirmacion == null || !nueva.equals(confirmacion)) {
            errors.put("confirmacionContrasena", "Las contraseñas deben coincidir exactamente.");
        }
        if (!errors.isEmpty()) throw RecoveryException.validation(errors);

        String correo = requireEmail(correoRaw);
        var account = store.findByEmail(correo).orElseThrow(RecoveryException::invalidCode);
        // Hash bajo bloqueo: evita reutilizar la contraseña actual (Argon2 con salt distinto parecería "nueva").
        String actualHash = store.lockPasswordHash(account.userId()).orElseThrow(RecoveryException::invalidCode);
        if (passwords.matches(nueva, actualHash)) {
            throw RecoveryException.validation(Map.of("nuevaContrasena",
                    "La nueva contraseña debe ser distinta de la actual."));
        }
        Instant now = store.now();
        var row = store.lockLatestActive(account.userId()).orElseThrow(RecoveryException::invalidCode);
        if (store.updatePassword(account.userId(), passwords.encode(nueva)) != 1) {
            throw RecoveryException.invalidCode();
        }
        store.markConsumed(row.id(), now);
        store.invalidateActive(account.userId());
        restriccion.reiniciarTrasRestablecimiento(account.userId(), now);
        sesiones.revocarTodas(account.userId(), now);
        lastDevCodes.remove(correo);
    }

    private static String normalizeEmail(String raw) {
        if (raw == null) return null;
        String correo = raw.strip().toLowerCase(Locale.ROOT);
        if (correo.length() < 5 || correo.length() > 254) return null;
        int at = correo.indexOf('@');
        if (at < 1 || at != correo.lastIndexOf('@')) return null;
        String local = correo.substring(0, at);
        String domain = correo.substring(at + 1);
        if (local.isEmpty() || domain.length() < 3 || !domain.contains(".")
                || domain.startsWith(".") || domain.endsWith(".")
                || local.contains(" ") || domain.contains(" ")) {
            return null;
        }
        return correo;
    }

    private static String requireEmail(String raw) {
        String correo = normalizeEmail(raw);
        if (correo == null) throw RecoveryException.validation(Map.of("correo", "Ingresa un correo válido."));
        return correo;
    }

    private String generateCode() {
        int n = random.nextInt(1_000_000);
        return String.format("%06d", n);
    }

    private static String hash(String code) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(code.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception ex) {
            throw new IllegalStateException(ex);
        }
    }

    private static boolean constantTimeEquals(String a, String b) {
        if (a == null || b == null || a.length() != b.length()) return false;
        int r = 0;
        for (int i = 0; i < a.length(); i++) r |= a.charAt(i) ^ b.charAt(i);
        return r == 0;
    }
}
