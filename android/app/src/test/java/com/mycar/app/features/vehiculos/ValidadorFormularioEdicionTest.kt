package com.mycar.app.features.vehiculos

import com.mycar.app.features.vehiculos.data.*
import com.mycar.app.features.vehiculos.domain.FormularioRegistroVehiculo
import com.mycar.app.features.vehiculos.domain.ValidadorFormularioEdicion
import org.junit.Assert.*
import org.junit.Test

class ValidadorFormularioEdicionTest {
    private val catalogos = CatalogosRegistroDto(
        listOf(UsoRegistroDto("PARTICULAR", "Particular")),
        listOf(MotorRegistroDto(1, "COMBUSTION", "Combustión", false)),
        listOf(CombustibleRegistroDto(1, "GASOLINA", "Gasolina")),
        listOf()
    )

    @Test
    fun aceptaCambiosGeneralesSinPlacaNiKm() {
        val form = base().copy(color = "Rojo", anioFabricacion = "2021")
        assertTrue(ValidadorFormularioEdicion.validar(form, catalogos, tieneTive = false).isEmpty())
    }

    @Test
    fun rechazaVinConIProhibida() {
        val form = base().copy(numeroVin = "1HGCM82633I004352")
        val errores = ValidadorFormularioEdicion.validar(form, catalogos, tieneTive = false)
        assertTrue(errores.containsKey("numeroVin"))
    }

    @Test
    fun conTiveNoValidaCambioDeIdentificadoresEnCliente() {
        val form = base().copy(numeroVin = "1HGCM82633I004352")
        val errores = ValidadorFormularioEdicion.validar(form, catalogos, tieneTive = true)
        assertFalse(errores.containsKey("numeroVin"))
    }

    private fun base() = FormularioRegistroVehiculo(
        marca = "Toyota", modelo = "Corolla", usoVehiculoCodigo = "PARTICULAR",
        placa = "ABC123", anioFabricacion = "2020", color = "Azul",
        idTipoMotor = "1", idCombustible = "1", kilometrajeInicial = "1000"
    )
}
