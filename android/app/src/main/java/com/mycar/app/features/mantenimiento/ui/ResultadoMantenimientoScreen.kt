package com.mycar.app.features.mantenimiento.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material3.*
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.mycar.app.features.mantenimiento.data.RepuestoRf17Dto
import com.mycar.app.features.mantenimiento.data.ResultadoRf17Dto
import com.mycar.app.features.mantenimiento.viewmodel.OfertaProgramarAlerta
import com.mycar.app.features.mantenimiento.viewmodel.ResumenConfirmacionRf17
import com.mycar.app.ui.theme.MyCarNavy
import com.mycar.app.ui.theme.MyCarStatusActivo
import com.mycar.app.ui.theme.MyCarTile
import java.math.BigDecimal
import java.math.RoundingMode

@Composable
internal fun ResultadoMantenimientoScreen(
    r: ResultadoRf17Dto,
    modifier: Modifier,
    onVolver: () -> Unit,
    oferta: OfertaProgramarAlerta? = null,
    resumen: ResumenConfirmacionRf17? = null,
    atencionDesdeAlerta: Boolean = false,
    onProgramarAlerta: (OfertaProgramarAlerta) -> Unit = {},
    onVerMisAlertas: (() -> Unit)? = null
) {
    Column(
        modifier
            .fillMaxSize()
            .testTag("rf17.resultado")
            .statusBarsPadding()
            .navigationBarsPadding()
            .verticalScroll(rememberScrollState())
            .padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(18.dp),
        horizontalAlignment = Alignment.CenterHorizontally
    ) {
        Spacer(Modifier.height(8.dp))
        Surface(shape = CircleShape, color = MyCarTile) {
            Icon(
                Icons.Filled.CheckCircle,
                contentDescription = null,
                tint = MyCarStatusActivo,
                modifier = Modifier.padding(18.dp).size(56.dp)
            )
        }
        Text(
            if (atencionDesdeAlerta) "Alerta atendida" else "Mantenimiento registrado",
            style = MaterialTheme.typography.headlineSmall,
            fontWeight = FontWeight.Bold,
            color = MyCarNavy,
            textAlign = TextAlign.Center
        )
        Text(
            if (atencionDesdeAlerta)
                "Se registró el mantenimiento y la alerta quedó REALIZADA."
            else
                "El registro ha sido guardado correctamente.",
            style = MaterialTheme.typography.bodyMedium,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
            textAlign = TextAlign.Center
        )

        if (resumen != null) {
            SeccionConfirmacion("Vehículo") {
                resumen.placa?.let { DatoResultado("Placa", it) }
                resumen.marcaModelo?.let { DatoResultado("Marca y modelo", it) }
                DatoResultado(
                    "Taller asociado",
                    when {
                        resumen.sinTaller -> "Sin taller"
                        !resumen.tallerNombre.isNullOrBlank() -> resumen.tallerNombre
                        else -> "Sin taller"
                    }
                )
            }
            SeccionConfirmacion("Detalle del mantenimiento") {
                DatoResultado("Número de registro", r.idMantenimiento?.toString() ?: "—")
                resumen.tipoNombre?.let { DatoResultado("Tipo de mantenimiento", it) }
                DatoResultado("Fecha real del servicio", r.fechaServicio?.let(::fechaServicioVisible) ?: "—")
                DatoResultado("Kilometraje real del servicio", r.kmServicio?.let { "$it km" } ?: "—")
                DatoResultado("Estado", r.estado ?: "REALIZADO")
            }
            val costo = r.costoTotal
            val obs = resumen.observaciones
            if (costo != null || !obs.isNullOrBlank()) {
                SeccionConfirmacion("Costo y observaciones") {
                    if (costo != null) DatoResultado("Costo", formatoSoles(costo))
                    if (!obs.isNullOrBlank()) DatoResultado("Observaciones", obs)
                }
            }
            SeccionConfirmacion("Repuestos utilizados") {
                if (resumen.repuestos.isEmpty()) {
                    Text(
                        "Sin repuestos registrados",
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                } else {
                    resumen.repuestos.forEachIndexed { i, p ->
                        RepuestoConfirmacion(i + 1, p)
                        if (i < resumen.repuestos.lastIndex) Spacer(Modifier.height(8.dp))
                    }
                }
            }
            if (resumen.proximaFecha != null || resumen.proximoKm != null) {
                SeccionConfirmacion("Próxima recomendación") {
                    resumen.proximaFecha?.let { DatoResultado("Próxima fecha recomendada", fechaServicioVisible(it)) }
                    resumen.proximoKm?.let { DatoResultado("Próximo kilometraje recomendado", "$it km") }
                }
            }
            if (resumen.alertaCreada || !resumen.mensajeAlerta.isNullOrBlank()) {
                SeccionConfirmacion("Alerta preventiva") {
                    Text(
                        resumen.mensajeAlerta
                            ?: if (resumen.alertaCreada)
                                "Se creó la alerta con la recomendación indicada."
                            else "",
                        color = if (resumen.alertaCreada) MyCarNavy
                        else MaterialTheme.colorScheme.error,
                        fontWeight = FontWeight.Medium
                    )
                }
            }
        } else {
            OutlinedCard(
                Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(18.dp),
                colors = CardDefaults.outlinedCardColors(containerColor = MaterialTheme.colorScheme.surface)
            ) {
                Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    DatoResultado("Número de registro", r.idMantenimiento?.toString() ?: "—")
                    DatoResultado("Fecha del servicio", r.fechaServicio?.let(::fechaServicioVisible) ?: "—")
                    DatoResultado("Kilometraje del servicio", r.kmServicio?.let { "$it km" } ?: "—")
                    DatoResultado("Costo total", r.costoTotal?.let { formatoSoles(it) } ?: "No informado")
                    DatoResultado("Repuestos", r.cantidadRepuestos?.toString() ?: "—")
                }
            }
        }

        if (oferta != null && resumen?.alertaCreada != true) {
            AlertDialog(
                onDismissRequest = onVolver,
                shape = RoundedCornerShape(18.dp),
                containerColor = MaterialTheme.colorScheme.surface,
                icon = {
                    Surface(shape = CircleShape, color = MyCarTile) {
                        Icon(
                            Icons.Filled.CheckCircle,
                            contentDescription = null,
                            tint = MyCarStatusActivo,
                            modifier = Modifier.padding(10.dp).size(28.dp)
                        )
                    }
                },
                title = {
                    Text(
                        "¿Crear alerta preventiva?",
                        fontWeight = FontWeight.Bold,
                        color = MyCarNavy,
                        textAlign = TextAlign.Center
                    )
                },
                text = {
                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Text(
                            "Usaremos la recomendación que ya ingresaste. Podrás verla después en Mis alertas.",
                            style = MaterialTheme.typography.bodyMedium,
                            color = MaterialTheme.colorScheme.onSurfaceVariant,
                            textAlign = TextAlign.Center
                        )
                        Surface(
                            shape = RoundedCornerShape(12.dp),
                            color = MyCarTile,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Column(
                                Modifier.padding(horizontal = 14.dp, vertical = 12.dp),
                                verticalArrangement = Arrangement.spacedBy(6.dp)
                            ) {
                                Text(
                                    oferta.servicioOtro?.takeIf { it.isNotBlank() } ?: oferta.codigoTipo,
                                    fontWeight = FontWeight.SemiBold,
                                    color = MyCarNavy
                                )
                                oferta.proximaFecha?.let {
                                    Text(
                                        "Próxima fecha: ${fechaServicioVisible(it)}",
                                        style = MaterialTheme.typography.bodySmall
                                    )
                                }
                                oferta.proximoKm?.let {
                                    Text(
                                        "Próximo kilometraje: $it km",
                                        style = MaterialTheme.typography.bodySmall
                                    )
                                }
                            }
                        }
                    }
                },
                confirmButton = {
                    Button(
                        onClick = { onProgramarAlerta(oferta) },
                        shape = RoundedCornerShape(12.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = MyCarNavy),
                        modifier = Modifier.testTag("rf17.programar.alerta")
                    ) { Text("Sí, crear alerta") }
                },
                dismissButton = {
                    TextButton(
                        onClick = onVolver,
                        modifier = Modifier.testTag("rf17.resultado.volver")
                    ) { Text("Solo guardar") }
                }
            )
        } else {
            if (resumen?.alertaCreada == true && onVerMisAlertas != null) {
                Button(
                    onClick = onVerMisAlertas,
                    modifier = Modifier.fillMaxWidth().testTag("rf17.resultado.ver.alertas"),
                    shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = MyCarNavy)
                ) { Text("Ver en Mis alertas") }
                OutlinedButton(
                    onClick = onVolver,
                    modifier = Modifier.fillMaxWidth().testTag("rf17.resultado.volver"),
                    shape = RoundedCornerShape(14.dp)
                ) { Text("Ver historial") }
            } else {
                Button(
                    onClick = onVolver,
                    modifier = Modifier.fillMaxWidth().testTag("rf17.resultado.volver"),
                    shape = RoundedCornerShape(14.dp),
                    colors = ButtonDefaults.buttonColors(containerColor = MyCarNavy)
                ) {
                    Text(
                        if (atencionDesdeAlerta) "Volver al detalle de la alerta" else "Ver historial"
                    )
                }
                OutlinedButton(
                    onClick = onVolver,
                    modifier = Modifier.fillMaxWidth(),
                    shape = RoundedCornerShape(14.dp)
                ) {
                    Text(if (atencionDesdeAlerta) "Cerrar" else "Volver al vehículo")
                }
            }
        }
    }
}

@Composable
private fun SeccionConfirmacion(titulo: String, content: @Composable ColumnScope.() -> Unit) {
    OutlinedCard(
        Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(18.dp),
        colors = CardDefaults.outlinedCardColors(containerColor = MaterialTheme.colorScheme.surface)
    ) {
        Column(Modifier.padding(20.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Text(titulo, fontWeight = FontWeight.Bold, color = MyCarNavy)
            content()
        }
    }
}

@Composable
private fun RepuestoConfirmacion(indice: Int, p: RepuestoRf17Dto) {
    Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
        Text("$indice. ${p.nombre}", fontWeight = FontWeight.SemiBold, color = MyCarNavy)
        p.marca?.takeIf { it.isNotBlank() }?.let {
            Text("Marca: $it", color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
        Text("Cantidad: ${p.cantidad}", color = MaterialTheme.colorScheme.onSurfaceVariant)
        p.precioUnitario?.let {
            Text("Precio unitario: ${formatoSoles(it)}", color = MaterialTheme.colorScheme.onSurfaceVariant)
        }
    }
}

@Composable
private fun DatoResultado(label: String, value: String) {
    Column(verticalArrangement = Arrangement.spacedBy(3.dp)) {
        Text(label, style = MaterialTheme.typography.labelMedium, color = MaterialTheme.colorScheme.onSurfaceVariant)
        Text(value, style = MaterialTheme.typography.bodyLarge, fontWeight = FontWeight.Medium, color = MyCarNavy)
    }
}

private fun formatoSoles(v: BigDecimal): String {
    val n = v.setScale(2, RoundingMode.HALF_UP)
    return "S/ $n"
}
