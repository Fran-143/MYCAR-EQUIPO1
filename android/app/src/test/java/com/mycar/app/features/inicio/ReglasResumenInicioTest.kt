package com.mycar.app.features.inicio

import com.mycar.app.features.inicio.domain.*
import com.mycar.app.features.vehiculos.data.VehiculoResumenDto
import com.mycar.app.features.historial.domain.MantenimientoHistorial
import org.junit.Assert.*
import org.junit.Test
import java.time.LocalDate

internal fun autoInicio(id:Long=1,principal:Boolean=true,estado:String="ACTIVO") =
    VehiculoResumenDto(id,"A1B234","Toyota","Corolla",2020,"Particular","Gris","Combustión","Gasolina",estado,principal,58240)
class ReglasResumenInicioTest {
    @Test fun seleccionInicialEsPrincipalAunqueNoSeaElPrimero() {
        assertEquals(2L,ReglasResumenInicio.validarYSeleccionar(listOf(autoInicio(1,false),autoInicio(2)),null))
    }
    @Test fun conservaSeleccionSinModificarElPrincipal() {
        val lista=listOf(autoInicio(1),autoInicio(2,false))
        assertEquals(2L,ReglasResumenInicio.validarYSeleccionar(lista,2)); assertTrue(lista[0].principal);assertFalse(lista[1].principal)
    }
    @Test fun vacioEsVacioYNoUnVehiculoDeEjemplo() { assertNull(ReglasResumenInicio.validarYSeleccionar(emptyList(),8)) }
    @Test fun noInventaPrincipalCuandoFaltaOHayMasDeUno() {
        assertThrows(ErrorResumenInicio::class.java) { ReglasResumenInicio.validarYSeleccionar(listOf(autoInicio(1,false)),null) }
        assertThrows(ErrorResumenInicio::class.java) { ReglasResumenInicio.validarYSeleccionar(listOf(autoInicio(1),autoInicio(2)),null) }
    }
    @Test fun rechazaInactivosEIdentificadoresDuplicados() {
        assertThrows(ErrorResumenInicio::class.java) { ReglasResumenInicio.validarYSeleccionar(listOf(autoInicio(estado="INACTIVO")),null) }
        assertThrows(ErrorResumenInicio::class.java) { ReglasResumenInicio.validarYSeleccionar(listOf(autoInicio(),autoInicio(principal=false)),null) }
    }
    @Test fun seleccionQueDejoDeEstarActivaVuelveAlPrincipal() {
        assertEquals(1L,ReglasResumenInicio.validarYSeleccionar(listOf(autoInicio()),9))
    }
    @Test fun ultimoMantenimientoExcluyeAnuladosYDesempataPorId() {
        fun m(id:Long,estado:String,fecha:String)=MantenimientoHistorial(id,"FRENOS","Frenos",null,LocalDate.parse(fecha),50000,estado,null)
        val elegido=ReglasResumenInicio.ultimoRealizado(listOf(m(9,"ANULADO","2026-10-27"),m(2,"REALIZADO","2026-10-25"),m(3,"REALIZADO","2026-10-25")))
        assertEquals(3L,elegido?.id)
        assertNull(ReglasResumenInicio.ultimoRealizado(listOf(m(9,"ANULADO","2026-10-27"))))
    }

    @Test fun inicioLimitaAlertasATresPorPrioridad() {
        fun a(id: Long, estado: String) = ResumenAlertaInicio(id, "A$id", estado)
        val top = ReglasResumenInicio.alertasParaInicio(
            listOf(
                a(1, "PROXIMA"), a(2, "PROGRAMADA"), a(3, "VENCIDA"),
                a(4, "PENDIENTE"), a(5, "VENCIDA"), a(6, "PROXIMA"), a(7, "PENDIENTE")
            )
        )
        assertEquals(listOf(5L, 3L, 7L), top.map { it.id })
        assertEquals(3, top.size)
    }

    @Test fun inicioLimitaMantenimientosYTalleresATres() {
        fun m(id: Long, fecha: String) =
            MantenimientoHistorial(id, "FRENOS", "Frenos", null, LocalDate.parse(fecha), 50000, "REALIZADO", null)
        val recientes = ReglasResumenInicio.recientesRealizados(
            listOf(m(1, "2026-01-01"), m(2, "2026-03-01"), m(3, "2026-02-01"), m(4, "2026-04-01"))
        )
        assertEquals(listOf(4L, 2L, 3L), recientes.map { it.id })
        val talleres = ReglasResumenInicio.talleresParaInicio(
            listOf(
                ResumenTallerInicio(1, "A"), ResumenTallerInicio(4, "B"),
                ResumenTallerInicio(2, "C"), ResumenTallerInicio(3, "D")
            )
        )
        assertEquals(listOf(4L, 3L, 2L), talleres.map { it.id })
    }
    @Test fun barraTieneExactamenteLasCuatroSeccionesSolicitadas() {
        assertEquals(listOf("Inicio","Vehículos","Historial","Alertas"),SeccionMyCar.entries.map { it.titulo })
    }
    @Test fun atrasSecundariaVuelveASuOrigenSinDuplicarPestanas() {
        val origen=NavegacionInicio().abrir(SeccionMyCar.VEHICULOS)
        assertEquals(origen,origen.abrir(SecundariaMyCar.PERFIL).atras())
        assertEquals(NavegacionInicio(),origen.atras())
        assertEquals(origen,origen.abrir(SeccionMyCar.VEHICULOS))
    }

    @Test fun atrasSoatVuelveAConfigurarODetalle() {
        val detalle = NavegacionInicio(SeccionMyCar.VEHICULOS, SecundariaMyCar.DETALLE)
        val config = detalle.abrir(SecundariaMyCar.SOAT_CONFIGURAR)
        assertEquals(config, config.abrir(SecundariaMyCar.SOAT_CORREGIR).atras())
        assertEquals(config, config.abrir(SecundariaMyCar.SOAT_RENOVAR).atras())
        assertEquals(detalle, config.atras())
    }

    @Test fun atrasKilometrajeNoFuerzaDetalleViejo() {
        val desdeInicio = NavegacionInicio(SeccionMyCar.INICIO, SecundariaMyCar.KILOMETRAJE)
        assertEquals(NavegacionInicio(SeccionMyCar.INICIO, null), desdeInicio.atras())
        val desdeVehiculos = NavegacionInicio(SeccionMyCar.VEHICULOS, SecundariaMyCar.KILOMETRAJE)
        assertEquals(NavegacionInicio(SeccionMyCar.VEHICULOS, null), desdeVehiculos.atras())
    }
}
