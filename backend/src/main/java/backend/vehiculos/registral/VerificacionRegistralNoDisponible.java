package backend.vehiculos.registral;

import org.springframework.stereotype.Component;

import java.util.Optional;

/**
 * Implementación MVP: no hay proveedor externo contratado.
 * No se cablea al flujo de {@code RegistroVehiculoService}.
 */
@Component
public class VerificacionRegistralNoDisponible implements VerificacionRegistralVehiculoPort {

    @Override
    public Optional<ResultadoVerificacionRegistral> consultarPorPlaca(String placa) {
        return Optional.empty();
    }
}
