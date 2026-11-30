package backend.vehiculos.registral;

import java.util.Optional;

/**
 * Puerto para una futura verificación registral externa (p. ej. consulta vehicular peruana).
 * <p>
 * Distinto de: (1) validación de formato de placa y (2) unicidad de placa dentro de MyCar.
 * El registro RF08 NO debe depender de este puerto mientras no exista un proveedor autorizado.
 * No simular éxito ni afirmar verificación SUNARP.
 */
public interface VerificacionRegistralVehiculoPort {

    /**
     * Consulta registral externa por placa. Mientras no haya proveedor, las implementaciones
     * deben devolver vacío y no inventar datos del vehículo.
     */
    Optional<ResultadoVerificacionRegistral> consultarPorPlaca(String placa);

    record ResultadoVerificacionRegistral(
            String placa,
            String fuente,
            boolean verificadoOficialmente
    ) {
    }
}
