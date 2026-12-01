package com.mycar.app.features.soat.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CalendarMonth
import androidx.compose.material.icons.filled.KeyboardArrowDown
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.DatePicker
import androidx.compose.material3.DatePickerDialog
import androidx.compose.material3.SelectableDates
import androidx.compose.material3.rememberDatePickerState
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.unit.dp
import com.mycar.app.features.soat.domain.AseguradoraCatalogoItem
import com.mycar.app.features.soat.domain.AseguradoraCatalogoVivo
import com.mycar.app.features.soat.domain.AseguradoraSoat
import com.mycar.app.features.soat.domain.SoatFormulario
import com.mycar.app.ui.theme.MyCarMuted
import com.mycar.app.ui.theme.MyCarNavy
import com.mycar.app.ui.theme.MyCarOutlineSoft
import java.time.Instant
import java.time.LocalDate
import java.time.ZoneOffset

@Composable
fun SoatCampoPlaceholder(
    etiqueta: String,
    valor: String,
    onChange: (String) -> Unit,
    placeholder: String,
    error: String? = null,
    enabled: Boolean = true,
    keyboard: KeyboardType = KeyboardType.Text,
    mayusculas: Boolean = false,
    trailing: (@Composable () -> Unit)? = null
) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(etiqueta, style = MaterialTheme.typography.labelLarge, color = MyCarMuted)
        OutlinedTextField(
            value = valor,
            onValueChange = { raw ->
                val t = if (mayusculas) SoatFormulario.aMayusculasConservandoCursor(raw) else raw
                onChange(t)
            },
            enabled = enabled,
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
            isError = error != null,
            placeholder = { Text(placeholder, color = MyCarMuted.copy(alpha = 0.75f)) },
            singleLine = true,
            keyboardOptions = KeyboardOptions(
                keyboardType = keyboard,
                capitalization = if (mayusculas) KeyboardCapitalization.Characters else KeyboardCapitalization.None
            ),
            trailingIcon = trailing
        )
        error?.let { Text(it, color = Color(0xFFC62828), style = MaterialTheme.typography.bodySmall) }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SoatCampoFecha(
    etiqueta: String,
    valorUi: String,
    onChange: (String) -> Unit,
    error: String? = null,
    enabled: Boolean = true,
    placeholder: String = "DD/MM/AAAA",
    fechaMinima: LocalDate? = null,
    fechaMaxima: LocalDate? = null
) {
    var mostrarPicker by remember { mutableStateOf(false) }
    var field by remember(valorUi) {
        mutableStateOf(TextFieldValue(valorUi, TextRange(valorUi.length)))
    }
    LaunchedEffect(valorUi) {
        if (valorUi != field.text) {
            field = TextFieldValue(valorUi, TextRange(valorUi.length))
        }
    }
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(etiqueta, style = MaterialTheme.typography.labelLarge, color = MyCarMuted)
        OutlinedTextField(
            value = field,
            onValueChange = { nuevo ->
                val digitosAntes = field.text.count { it.isDigit() }
                val digitosNuevos = nuevo.text.count { it.isDigit() }
                val enmascarado = SoatFormulario.aplicarMascaraFecha(nuevo.text)
                // Al borrar, respetar el cursor del usuario; al escribir, ir al final del grupo.
                val cursor = if (digitosNuevos < digitosAntes) {
                    nuevo.selection.start.coerceIn(0, enmascarado.length)
                } else {
                    enmascarado.length
                }
                field = TextFieldValue(enmascarado, TextRange(cursor))
                onChange(enmascarado)
            },
            enabled = enabled,
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
            isError = error != null,
            placeholder = { Text(placeholder, color = MyCarMuted.copy(alpha = 0.75f)) },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number),
            trailingIcon = {
                IconButton(onClick = { if (enabled) mostrarPicker = true }, enabled = enabled) {
                    Icon(Icons.Filled.CalendarMonth, contentDescription = "Abrir calendario", tint = MyCarNavy)
                }
            }
        )
        error?.let { Text(it, color = Color(0xFFC62828), style = MaterialTheme.typography.bodySmall) }
    }
    if (mostrarPicker) {
        val hoy = SoatFormulario.hoyLima()
        val inicialRaw = SoatFormulario.parsearFecha(valorUi) ?: hoy
        val inicial = inicialRaw
            .let { if (fechaMinima != null && it.isBefore(fechaMinima)) fechaMinima else it }
            .let { if (fechaMaxima != null && it.isAfter(fechaMaxima)) fechaMaxima else it }
        val limites = remember(fechaMinima, fechaMaxima) {
            object : SelectableDates {
                override fun isSelectableDate(utcTimeMillis: Long): Boolean {
                    val d = Instant.ofEpochMilli(utcTimeMillis).atZone(ZoneOffset.UTC).toLocalDate()
                    if (fechaMinima != null && d.isBefore(fechaMinima)) return false
                    if (fechaMaxima != null && d.isAfter(fechaMaxima)) return false
                    return true
                }
            }
        }
        val state = rememberDatePickerState(
            initialSelectedDateMillis = inicial.atStartOfDay(ZoneOffset.UTC).toInstant().toEpochMilli(),
            selectableDates = limites
        )
        DatePickerDialog(
            onDismissRequest = { mostrarPicker = false },
            confirmButton = {
                TextButton(onClick = {
                    val millis = state.selectedDateMillis
                    if (millis != null) {
                        val fecha = Instant.ofEpochMilli(millis).atZone(ZoneOffset.UTC).toLocalDate()
                        val ui = SoatFormulario.fechaIsoAUi(fecha.toString())
                        field = TextFieldValue(ui, TextRange(ui.length))
                        onChange(ui)
                    }
                    mostrarPicker = false
                }) { Text("Aceptar") }
            },
            dismissButton = {
                TextButton(onClick = { mostrarPicker = false }) { Text("Cancelar") }
            }
        ) {
            DatePicker(state = state)
        }
    }
}

@Composable
fun SoatSelectorAseguradora(
    valor: String,
    onChange: (String) -> Unit,
    error: String? = null,
    enabled: Boolean = true
) {
    var abierto by remember { mutableStateOf(false) }
    var filtro by remember { mutableStateOf("") }
    var modoOtra by remember { mutableStateOf(false) }
    var nombreLibre by remember { mutableStateOf("") }
    val catalogo = AseguradoraCatalogoVivo.activas()
    val seleccion: AseguradoraCatalogoItem? = remember(valor, catalogo, modoOtra) {
        val match = AseguradoraCatalogoVivo.resolver(valor)
        when {
            match != null && !match.permiteNombreLibre -> match
            modoOtra || (match?.permiteNombreLibre == true) ->
                catalogo.firstOrNull { it.permiteNombreLibre }
            match == null && valor.isNotBlank() && AseguradoraCatalogoVivo.otraActiva() &&
                AseguradoraSoat.porCodigo(valor) == null ->
                catalogo.firstOrNull { it.permiteNombreLibre }
            else -> match
        }
    }
    LaunchedEffect(valor, catalogo) {
        val match = AseguradoraCatalogoVivo.resolver(valor)
        if (match?.permiteNombreLibre == true) {
            modoOtra = true
        } else if (match == null && valor.isNotBlank() && AseguradoraCatalogoVivo.otraActiva() &&
            AseguradoraSoat.porCodigo(valor) == null
        ) {
            modoOtra = true
            nombreLibre = valor
        } else if (match != null && !match.permiteNombreLibre) {
            modoOtra = false
            nombreLibre = ""
        }
    }
    val opciones = remember(filtro, catalogo) {
        val f = AseguradoraSoat.normalizar(filtro).orEmpty()
        catalogo.filter {
            f.isEmpty() ||
                AseguradoraSoat.normalizar(it.nombre)?.contains(f) == true ||
                AseguradoraSoat.normalizar(it.codigo)?.contains(f) == true
        }
    }
    val etiqueta = when {
        modoOtra -> seleccion?.nombre ?: "Otra aseguradora"
        seleccion != null -> seleccion.nombre
        valor.isNotBlank() -> valor
        else -> null
    }
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text("Aseguradora *", style = MaterialTheme.typography.labelLarge, color = MyCarMuted)
        Surface(
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
            color = Color.White,
            border = androidx.compose.foundation.BorderStroke(
                1.dp,
                if (error != null) Color(0xFFC62828) else MyCarOutlineSoft
            ),
            onClick = { if (enabled) abierto = true }
        ) {
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 16.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.SpaceBetween
            ) {
                Text(
                    etiqueta ?: "Selecciona una aseguradora",
                    color = if (etiqueta == null) MyCarMuted.copy(alpha = 0.75f) else MyCarNavy,
                    fontWeight = if (etiqueta == null) FontWeight.Normal else FontWeight.Medium
                )
                Icon(Icons.Filled.KeyboardArrowDown, contentDescription = null, tint = MyCarMuted)
            }
        }
        DropdownMenu(expanded = abierto, onDismissRequest = { abierto = false; filtro = "" }) {
            OutlinedTextField(
                value = filtro,
                onValueChange = { filtro = SoatFormulario.aMayusculasConservandoCursor(it) },
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 12.dp, vertical = 4.dp),
                placeholder = { Text("Buscar aseguradora") },
                singleLine = true,
                shape = RoundedCornerShape(10.dp)
            )
            opciones.forEach { a ->
                DropdownMenuItem(
                    text = { Text(a.nombre) },
                    onClick = {
                        if (a.permiteNombreLibre) {
                            modoOtra = true
                            nombreLibre = ""
                            onChange("")
                        } else {
                            modoOtra = false
                            nombreLibre = ""
                            onChange(a.nombre)
                        }
                        abierto = false
                        filtro = ""
                    }
                )
            }
            if (opciones.isEmpty()) {
                DropdownMenuItem(
                    text = { Text("Sin coincidencias", color = MyCarMuted) },
                    onClick = {},
                    enabled = false
                )
            }
        }
        if (modoOtra) {
            OutlinedTextField(
                value = nombreLibre.ifBlank { if (!AseguradoraCatalogoVivo.esOtra(valor)) valor else "" },
                onValueChange = {
                    nombreLibre = SoatFormulario.aMayusculasConservandoCursor(it)
                    onChange(nombreLibre.trim())
                },
                modifier = Modifier.fillMaxWidth(),
                label = { Text("Nombre de la aseguradora *") },
                singleLine = true,
                enabled = enabled,
                shape = RoundedCornerShape(12.dp)
            )
        }
        error?.let { Text(it, color = Color(0xFFC62828), style = MaterialTheme.typography.bodySmall) }
    }
}
