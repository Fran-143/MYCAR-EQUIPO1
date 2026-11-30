package com.mycar.app.features.mantenimiento

import com.mycar.app.features.mantenimiento.viewmodel.MantenimientoViewModel
import org.junit.Assert.assertEquals
import org.junit.Test
import java.time.LocalDate

class UnidadCantidadDesdeFechasTest {
    @Test
    fun semanasExactas() {
        val base = LocalDate.of(2026, 1, 1)
        assertEquals("SEMANAS" to 4, MantenimientoViewModel.unidadCantidadDesdeFechas(base, base.plusDays(28)))
    }

    @Test
    fun mesesExactos() {
        val base = LocalDate.of(2026, 1, 15)
        assertEquals("MESES" to 3, MantenimientoViewModel.unidadCantidadDesdeFechas(base, base.plusMonths(3)))
    }

    @Test
    fun mananaUsaUnDiaExacto() {
        val base = LocalDate.of(2026, 11, 25)
        assertEquals("DIAS" to 1, MantenimientoViewModel.unidadCantidadDesdeFechas(base, base.plusDays(1)))
        assertEquals(
            LocalDate.of(2026, 11, 26),
            MantenimientoViewModel.fechaObjetivoDesde(base, "DIAS", 1)
        )
    }

    @Test
    fun diasArbitrariosUsanDiasExactos() {
        val base = LocalDate.of(2026, 1, 1)
        assertEquals("DIAS" to 10, MantenimientoViewModel.unidadCantidadDesdeFechas(base, base.plusDays(10)))
    }

    @Test
    fun soloFechaIsoTruncaDatetime() {
        assertEquals("2026-11-25", MantenimientoViewModel.soloFechaIso("2026-11-25T00:00:00"))
    }
}
