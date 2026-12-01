package com.mycar.app.features.alertas

import com.mycar.app.features.alertas.domain.DatosAlerta
import com.mycar.app.features.alertas.viewmodel.AlertasViewModel
import com.mycar.app.features.alertas.viewmodel.FiltroAlertas
import org.junit.Assert.assertEquals
import org.junit.Test

class AlertasOrdenPrioridadTest {
    private fun alerta(id: Long, estado: String, fecha: String?) =
        DatosAlerta(id, "Aceite", "POR_TIEMPO", estado, fecha, null, null, "CAMBIO_ACEITE")

    @Test
    fun porDefectoPrioridadVencidaPendienteProximaProgramada() {
        val lista = listOf(
            alerta(1, "PROGRAMADA", "2026-12-01"),
            alerta(2, "VENCIDA", "2026-10-01"),
            alerta(3, "PROXIMA", "2026-11-20"),
            alerta(4, "PENDIENTE", "2026-11-10")
        )
        val orden = AlertasViewModel.filtrarYOrdenar(lista, FiltroAlertas.TODAS, recientes = null)
            .map { it.estado }
        assertEquals(listOf("VENCIDA", "PENDIENTE", "PROXIMA", "PROGRAMADA"), orden)
    }

    @Test
    fun recientesIgnoraPrioridadYUsaIdDesc() {
        val lista = listOf(
            alerta(10, "VENCIDA", "2026-10-01"),
            alerta(40, "PROGRAMADA", "2026-12-20"),
            alerta(20, "PENDIENTE", "2026-11-10")
        )
        val ids = AlertasViewModel.filtrarYOrdenar(lista, FiltroAlertas.TODAS, recientes = true)
            .map { it.id }
        assertEquals(listOf(40L, 20L, 10L), ids)
    }

    @Test
    fun antiguosIgnoraPrioridadYUsaIdAsc() {
        val lista = listOf(
            alerta(40, "PROGRAMADA", "2026-12-20"),
            alerta(10, "VENCIDA", "2026-10-01"),
            alerta(20, "PENDIENTE", "2026-11-10")
        )
        val ids = AlertasViewModel.filtrarYOrdenar(lista, FiltroAlertas.TODAS, recientes = false)
            .map { it.id }
        assertEquals(listOf(10L, 20L, 40L), ids)
    }
}
