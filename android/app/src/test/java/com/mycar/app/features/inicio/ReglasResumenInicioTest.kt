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
        assertEquals(2L,ReglasResumenInicio.validarYSeleccionar(lista,2, principalAnteriorConocido = 1L))
        assertTrue(lista[0].principal);assertFalse(lista[1].principal)
    }

    @Test fun alCambiarPrincipalReanclaInicioAlNuevo() {
        // Antes principal=1 (Corolla); usuario dejó seleccionado 1; ahora principal=2 (Kia).
        val lista = listOf(autoInicio(1, principal = false), autoInicio(2, principal = true))
        assertEquals(2L, ReglasResumenInicio.validarYSeleccionar(lista, anterior = 1L, principalAnteriorConocido = 1L))
    }

    @Test fun trasLimpiarStickyTrasCambioPrincipalEligeNuevo() {
        // reanclarTrasCambioPrincipal deja seleccionado=null y principalConocido=null
        val lista = listOf(autoInicio(1, principal = false), autoInicio(2, principal = true))
        assertEquals(2L, ReglasResumenInicio.validarYSeleccionar(lista, anterior = null, principalAnteriorConocido = null))
    }

    @Test fun sinPrincipalConocidoConservaStickyComoAntes() {
        val lista = listOf(autoInicio(1), autoInicio(2, false))
        assertEquals(2L, ReglasResumenInicio.validarYSeleccionar(lista, 2, principalAnteriorConocido = null))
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
    @Test fun recientesRealizadosLimitaATresMasRecientes() {
        fun m(id:Long,fecha:String)=MantenimientoHistorial(id,"FRENOS","Frenos",null,LocalDate.parse(fecha),50000,"REALIZADO",null)
        val ids = ReglasResumenInicio.recientesRealizados(
            listOf(m(1,"2026-01-01"), m(2,"2026-05-01"), m(3,"2026-03-01"), m(4,"2026-06-01"), m(5,"2026-02-01")),
            3
        ).map { it.id }
        assertEquals(listOf(4L, 2L, 3L), ids)
    }
    @Test fun alertasInicioPriorizaVencidasProximasPendientesYLimitaATres() {
        fun a(id: Long, estado: String, fecha: String? = null) =
            com.mycar.app.features.alertas.domain.DatosAlerta(
                id, "Servicio $id", "FECHA", estado, fecha, null, null, "ACEITE"
            )
        val resumen = ReglasResumenInicio.alertasParaInicio(
            listOf(
                a(1, "PENDIENTE", "2026-12-01"),
                a(2, "PROXIMA", "2026-11-28"),
                a(3, "VENCIDA", "2026-10-01"),
                a(4, "VENCIDA", "2026-09-01"),
                a(5, "PROXIMA", "2026-11-30"),
                a(6, "REALIZADA", "2026-08-01"),
                a(7, "PROGRAMADA", "2026-12-15"),
                a(8, "ANULADA", "2026-07-01")
            ),
            3
        )
        // PROXIMA se ordena por cercanía a LocalDate.now(); id 5 (hoy) precede a id 2 (pasado reciente).
        assertEquals(listOf(4L, 3L, 5L), resumen.map { it.id })
        assertEquals(listOf("VENCIDA", "VENCIDA", "PROXIMA"), resumen.map { it.estado })
    }
    @Test fun alertasInicioNoRellenaHastaTres() {
        fun a(id: Long, estado: String) =
            com.mycar.app.features.alertas.domain.DatosAlerta(
                id, "A$id", "FECHA", estado, "2026-11-01", null, null, "ACEITE"
            )
        assertEquals(2, ReglasResumenInicio.alertasParaInicio(listOf(a(1, "VENCIDA"), a(2, "PROXIMA")), 3).size)
        assertTrue(ReglasResumenInicio.alertasParaInicio(emptyList(), 3).isEmpty())
    }
    @Test fun talleresInicioPriorizaAsociadoLuegoRecientes() {
        fun t(id: Long, origen: String = "MANUAL") = com.mycar.app.features.talleres.domain.Taller(
            id = id, nombre = "T$id", telefono = null, direccion = null, origen = origen
        )
        val ids = ReglasResumenInicio.talleresParaInicio(
            listOf(t(1), t(4), t(2, "ASOCIADO"), t(3)), 3
        ).map { it.id }
        assertEquals(listOf(2L, 4L, 3L), ids)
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
}
