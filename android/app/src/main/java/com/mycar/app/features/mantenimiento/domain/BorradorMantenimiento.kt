package com.mycar.app.features.mantenimiento.domain

import com.mycar.app.features.mantenimiento.data.*
import java.math.BigDecimal
import java.time.LocalDate
import java.util.UUID

data class RepuestoBorrador(
    val idLocal: String = UUID.randomUUID().toString(),
    val nombre: String = "", val marca: String = "", val cantidad: String = "1",
    val precio: String = ""
)
data class BorradorMantenimiento(
    val idOperacion: String = UUID.randomUUID().toString(),
    val idVehiculo: Long? = null, val codigoTipo: String = "", val fecha: String = "",
    val fechaModificada: Boolean = false,
    val origen: String = "LECTURA", val lectura: Long? = null, val km: String = "",
    val servicioOtro: String = "", val observaciones: String = "", val costo: String = "",
    val proximaFecha: String = "", val proximoKm: String = "",
    /** null = Sin taller (no autoseleccionar favorito). */
    val idTaller: Long? = null,
    val repuestos: List<RepuestoBorrador> = emptyList(), val envioPendiente: Boolean = false
) {
    fun tieneContenido() = fechaModificada || codigoTipo.isNotBlank() || km.isNotBlank()
            || observaciones.isNotBlank() || servicioOtro.isNotBlank() || costo.isNotBlank()
            || proximaFecha.isNotBlank() || proximoKm.isNotBlank() || repuestos.isNotEmpty()
}

object ValidacionFormularioMantenimiento {
    /** Mismo tope de precisión monetaria del backend RF17 (10 enteros + 2 decimales). */
    val MAX_IMPORTE: BigDecimal = BigDecimal("9999999999.99")
    /** Mismo tope entero que la actualización de kilometraje (9 999 999.99 → 9 999 999). */
    const val MAX_KM_ENTERO: Int = 9_999_999
    private val formatoImporte = Regex("[0-9]+([.,][0-9]{1,2})?")

    fun importe(texto: String): BigDecimal? = texto.trim().takeIf { it.isNotEmpty() }
        ?.replace(',', '.')?.toBigDecimalOrNull()

    private fun importeValido(texto: String): Boolean = texto.isBlank() ||
        (formatoImporte.matches(texto.trim()) && importe(texto)?.let {
            it >= BigDecimal.ZERO && it <= MAX_IMPORTE && it.scale() <= 2
        } == true)

    /** Enteros + opcional '.'/',' + hasta 2 decimales; tope [MAX_IMPORTE]. */
    fun filtrarImporte(crudo: String): String {
        val limpio = buildString(crudo.length) {
            var punto = false
            var enteros = 0
            var decimales = 0
            for (c in crudo) {
                when {
                    c in '0'..'9' -> {
                        if (!punto) {
                            if (enteros >= 10) continue
                            append(c)
                            enteros++
                        } else {
                            if (decimales >= 2) continue
                            append(c)
                            decimales++
                        }
                    }
                    (c == '.' || c == ',') && !punto -> {
                        if (enteros == 0) continue
                        append('.')
                        punto = true
                    }
                }
            }
        }
        val valor = limpio.toBigDecimalOrNull() ?: return limpio
        return if (valor > MAX_IMPORTE) MAX_IMPORTE.toPlainString() else limpio
    }

    /** Solo dígitos, máximo 7 cifras (mismo techo que kilometraje vigente). */
    fun filtrarKmEntero(crudo: String): String =
        crudo.filter { it.isDigit() }.take(7)

    private fun longitud(texto: String) = texto.codePointCount(0, texto.length)
    fun repuesto(p: RepuestoBorrador): Map<String,String> = buildMap {
        if (p.nombre.isBlank() || longitud(p.nombre) > 140) put("nombre", "Nombre obligatorio, hasta 140 caracteres")
        if (longitud(p.marca) > 120) put("marca", "Hasta 120 caracteres")
        if (p.cantidad.toIntOrNull()?.let { it > 0 } != true) put("cantidad", "Cantidad entera mayor que cero")
        if (!importeValido(p.precio)) put("precio", "Usa un importe no negativo con hasta 2 decimales (ej. 12.50), sin miles")
    }
    fun formulario(b: BorradorMantenimiento, c: ContextoRf17Dto?): Map<String,String> = buildMap {
        if (c == null) { put("contexto", "Carga los datos antes de guardar"); return@buildMap }
        if (c.vehiculos.none { it.idVehiculo == b.idVehiculo }) put("idVehiculo", "Selecciona un vehículo disponible")
        if (c.tipos.none { it.codigo == b.codigoTipo }) {
            put(
                "codigoTipoMantenimiento",
                if (b.codigoTipo.isBlank()) "Selecciona un tipo disponible"
                else "Ese tipo ya no está activo. Elige otro del catálogo."
            )
        }
        val fecha = runCatching { LocalDate.parse(b.fecha) }.getOrNull()
        val hoy = runCatching { LocalDate.parse(c.fechaServidor.take(10)) }.getOrNull()
        if (fecha == null || hoy == null || fecha > hoy) {
            put("fechaServicio", "Usa una fecha de hoy o del pasado (no futura)")
        }
        val km = b.km.toIntOrNull()
        when {
            km == null || km <= 0 -> put("kmServicio", "El kilometraje debe ser un entero mayor que cero")
            km > MAX_KM_ENTERO -> put("kmServicio", "Número inválido. Máximo $MAX_KM_ENTERO km")
        }
        if (b.origen == "LECTURA" && b.lectura == null) put("idLecturaKmReferencia", "Selecciona una lectura del vehículo")
        if (b.origen !in listOf("LECTURA", "HISTORICO_MANUAL")) put("origenKmServicio", "Selecciona el origen")
        if (b.codigoTipo == "OTRO" && (b.servicioOtro.isBlank() || longitud(b.servicioOtro) > 160))
            put("servicioOtro", "Describe el servicio, hasta 160 caracteres")
        if (!importeValido(b.costo)) {
            put(
                "costoTotal",
                "Importe preciso no negativo, hasta 2 decimales (ej. 150.00). Máx. ${MAX_IMPORTE.toPlainString()}"
            )
        }
        if (b.proximaFecha.isNotBlank()) {
            val proxima = runCatching { LocalDate.parse(b.proximaFecha) }.getOrNull()
            when {
                proxima == null -> put("proximaFechaSugerida", "Selecciona una fecha válida")
                fecha != null && proxima <= fecha ->
                    put("proximaFechaSugerida", "Debe ser posterior a la fecha del servicio")
                hoy != null && !proxima.isAfter(hoy) ->
                    put("proximaFechaSugerida", "Para crear una alerta usa una fecha futura (después de hoy)")
            }
        }
        if (b.proximoKm.isNotBlank()) {
            val pk = b.proximoKm.toIntOrNull()
            when {
                pk == null -> put("proximoKmSugerido", "Número inválido")
                pk > MAX_KM_ENTERO -> put("proximoKmSugerido", "Número inválido. Máximo $MAX_KM_ENTERO km")
                km == null || pk <= km -> put("proximoKmSugerido", "Debe ser mayor que el kilometraje del servicio")
            }
        }
        b.repuestos.forEachIndexed { i, p -> repuesto(p).forEach { (k,v) -> put("repuestos[$i].$k",v) } }
    }
    fun solicitud(b: BorradorMantenimiento) = SolicitudRf17Dto(
        b.idOperacion, b.codigoTipo, b.fecha, requireNotNull(b.km.toIntOrNull()), b.origen,
        if (b.origen == "LECTURA") b.lectura else null, importe(b.costo),
        b.servicioOtro.takeIf { b.codigoTipo == "OTRO" }, b.observaciones.takeIf { it.isNotBlank() },
        b.proximaFecha.takeIf { it.isNotBlank() }, b.proximoKm.toIntOrNull(),
        b.idTaller,
        b.repuestos.map { RepuestoRf17Dto(it.nombre, it.marca.takeIf(String::isNotBlank),
            requireNotNull(it.cantidad.toIntOrNull()), importe(it.precio)) }
    )
}
