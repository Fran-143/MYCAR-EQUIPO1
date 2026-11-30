package com.mycar.app.features.inicio.ui

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.*
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import androidx.lifecycle.viewmodel.compose.LocalViewModelStoreOwner
import androidx.lifecycle.viewmodel.compose.viewModel
import com.mycar.app.R
import com.mycar.app.features.alertas.ui.AlertasRoute
import com.mycar.app.features.alertas.ui.ProgramarAlertaRoute
import com.mycar.app.features.alertas.viewmodel.BorradorAlerta
import com.mycar.app.features.historial.ui.FlujoHistorialMantenimiento
import com.mycar.app.features.autenticacion.ui.LocalConfirmedLogout
import com.mycar.app.features.inicio.domain.*
import com.mycar.app.features.inicio.viewmodel.ResumenInicioViewModel
import com.mycar.app.features.mantenimiento.viewmodel.OfertaProgramarAlerta
import com.mycar.app.features.notificaciones.ui.NotificacionesRoute
import com.mycar.app.features.perfil.ui.PerfilRoute
import com.mycar.app.features.perfil.viewmodel.PerfilViewModel
import com.mycar.app.features.sesion.viewmodel.SesionVehiculosViewModel
import com.mycar.app.features.vehiculos.ui.ActualizarKilometrajeRoute
import com.mycar.app.features.vehiculos.ui.DetalleVehiculoRoute
import com.mycar.app.features.vehiculos.ui.EditarVehiculoRoute
import com.mycar.app.features.vehiculos.ui.VehiculosRoute

/** Navegación única, siguiendo el patrón de estado Compose existente. No necesita otra biblioteca. */
@Composable
fun MyCarNavigation(
    solicitudVehiculos: Int = 0,
    sesion: SesionVehiculosViewModel = viewModel(),
    solicitudesNotificaciones: Int = 0,
    pushIdVehiculo: Long? = null,
    pushIdAlerta: Long? = null
) {
    val acceso by sesion.estado.collectAsStateWithLifecycle()
    val cuenta=acceso.cuenta
    var seccionNombre by rememberSaveable { mutableStateOf(SeccionMyCar.INICIO.name) }
    var secundariaNombre by rememberSaveable { mutableStateOf<String?>(null) }
    var vehiculoMantenimiento by rememberSaveable { mutableStateOf<Long?>(null) }
    var vehiculoDetalleId by rememberSaveable { mutableStateOf<Long?>(null) }
    var vehiculoKmId by rememberSaveable { mutableStateOf<Long?>(null) }
    var recargaInicio by rememberSaveable { mutableIntStateOf(0) }
    var recargaDetalle by rememberSaveable { mutableIntStateOf(0) }
    var recargaMantenimiento by rememberSaveable { mutableIntStateOf(0) }
    var kmOrigenDetalle by rememberSaveable { mutableStateOf(false) }
    var kmOverlayMantenimiento by rememberSaveable { mutableStateOf<Long?>(null) }
    var kmOverlayProgramar by rememberSaveable { mutableStateOf<Long?>(null) }
    var kmSesion by rememberSaveable { mutableIntStateOf(0) }
    var alertasProgramarId by rememberSaveable { mutableStateOf<Long?>(null) }
    var alertasSesion by rememberSaveable { mutableIntStateOf(0) }
    var vehiculoAlertas by rememberSaveable { mutableStateOf<Long?>(null) }
    var recargaAlertas by rememberSaveable { mutableIntStateOf(0) }
    var recargaProgramar by rememberSaveable { mutableIntStateOf(0) }
    var alertasFiltroTodasTrasExito by rememberSaveable { mutableStateOf(false) }
    var formularioAbierto by remember { mutableStateOf(false) }
    var borradorAlertaRf17 by remember { mutableStateOf<BorradorAlerta?>(null) }
    var detalleAlertaTrasAtencion by rememberSaveable { mutableStateOf<Long?>(null) }
    var formularioAtencionAlerta by remember { mutableStateOf(false) }
    val navegacion=NavegacionInicio(SeccionMyCar.valueOf(seccionNombre),secundariaNombre?.let(SecundariaMyCar::valueOf))
    fun navegar(n: NavegacionInicio) { seccionNombre=n.seccion.name; secundariaNombre=n.secundaria?.name; formularioAbierto=false }
    LaunchedEffect(solicitudVehiculos) { if(solicitudVehiculos>0) navegar(navegacion.abrir(SeccionMyCar.VEHICULOS)) }
    LaunchedEffect(solicitudesNotificaciones, pushIdVehiculo, pushIdAlerta, cuenta?.ciclo) {
        if (solicitudesNotificaciones <= 0 || cuenta == null) return@LaunchedEffect
        if (pushIdVehiculo != null && pushIdAlerta != null) {
            vehiculoAlertas = pushIdVehiculo
            detalleAlertaTrasAtencion = pushIdAlerta
            navegar(navegacion.abrir(SeccionMyCar.ALERTAS))
        } else {
            navegar(navegacion.abrir(SecundariaMyCar.NOTIFICACIONES))
        }
    }
    fun abrirDetalle(id: Long) { vehiculoDetalleId = id; navegar(navegacion.abrir(SecundariaMyCar.DETALLE)) }
    fun abrirEdicion(id: Long) { vehiculoDetalleId = id; navegar(navegacion.abrir(SecundariaMyCar.EDITAR_VEHICULO)) }
    fun abrirKilometraje(id: Long, desdeDetalle: Boolean = false) {
        kmSesion++
        vehiculoKmId = id
        kmOrigenDetalle = desdeDetalle
        navegar(navegacion.abrir(SecundariaMyCar.KILOMETRAJE))
    }
    fun abrirKmDesdeMantenimiento(id: Long) {
        kmSesion++
        kmOverlayMantenimiento = id
    }
    fun abrirKmDesdeProgramar(id: Long) {
        kmSesion++
        kmOverlayProgramar = id
    }
    fun abrirProgramarAlerta(id: Long, borrador: BorradorAlerta? = null) {
        alertasSesion++
        alertasProgramarId = id
        vehiculoAlertas = id
        borradorAlertaRf17 = borrador
        navegar(navegacion.abrir(SeccionMyCar.ALERTAS))
    }
    fun abrirProgramarDesdeRf17(oferta: OfertaProgramarAlerta) {
        val intervalo = oferta.proximoKm?.let { pk -> (pk - oferta.kmServicio).takeIf { it > 0 } }
        val criterio = when {
            intervalo != null && oferta.proximaFecha != null -> "AMBOS"
            intervalo != null -> "POR_KILOMETRAJE"
            else -> "POR_TIEMPO"
        }
        abrirProgramarAlerta(
            oferta.idVehiculo,
            BorradorAlerta(
                codigoTipo = oferta.codigoTipo,
                criterio = criterio,
                origenCalculo = "DESDE_MANTENIMIENTO",
                unidadTiempo = "MESES",
                cantidadTiempo = "6",
                intervaloKm = (intervalo ?: 5000).toString(),
                servicioOtro = oferta.servicioOtro.orEmpty(),
                idReferencia = oferta.idMantenimiento
            )
        )
    }
    LaunchedEffect(cuenta?.ciclo) {
        vehiculoMantenimiento=null; vehiculoDetalleId=null; vehiculoKmId=null
        kmOverlayMantenimiento=null; kmOverlayProgramar=null
        alertasProgramarId=null; formularioAbierto=false; secundariaNombre=null
        detalleAlertaTrasAtencion=null; formularioAtencionAlerta=false
        if(cuenta!=null) seccionNombre=SeccionMyCar.INICIO.name
    }
    BackHandler(enabled=!formularioAtencionAlerta && (navegacion.secundaria!=null || navegacion.seccion!=SeccionMyCar.INICIO ||
        kmOverlayMantenimiento!=null || kmOverlayProgramar!=null || alertasProgramarId!=null)) {
        when {
            kmOverlayProgramar != null -> kmOverlayProgramar = null
            kmOverlayMantenimiento != null -> kmOverlayMantenimiento = null
            alertasProgramarId != null -> alertasProgramarId = null
            navegacion.secundaria != null || navegacion.seccion != SeccionMyCar.INICIO -> navegar(navegacion.atras())
        }
    }
    val esquema=lightColorScheme(primary=Color(0xFF079FDC),onPrimary=Color.White,
        primaryContainer=Color(0xFFE2F5FF),onPrimaryContainer=Color(0xFF163468),
        background=Color(0xFFF2FAFF),surface=Color.White,onSurface=Color(0xFF163468))
    MaterialTheme(colorScheme=esquema) {
        Scaffold(contentWindowInsets=WindowInsets(0),bottomBar={
            if(navegacion.secundaria==null && !formularioAbierto && !formularioAtencionAlerta && kmOverlayMantenimiento==null && kmOverlayProgramar==null && alertasProgramarId==null)
                NavigationBar(containerColor=Color.White) {
                SeccionMyCar.entries.forEach { destino ->
                    val icono=when(destino) {
                        SeccionMyCar.INICIO -> R.drawable.ic_inicio_inicio
                        SeccionMyCar.VEHICULOS -> R.drawable.ic_vehiculo_predeterminado_rf08
                        SeccionMyCar.MANTENIMIENTOS -> R.drawable.ic_inicio_llave
                        SeccionMyCar.ALERTAS -> R.drawable.ic_inicio_campana
                    }
                    NavigationBarItem(selected=navegacion.seccion==destino,onClick={ navegar(navegacion.abrir(destino)) },
                        icon={ Icon(painterResource(icono),destino.titulo,modifier=Modifier.size(24.dp)) },
                        label={ Text(destino.titulo,fontSize=10.sp,maxLines=1,overflow=TextOverflow.Ellipsis) })
                }
            }
        }) { padding ->
            Box(Modifier.fillMaxSize().padding(bottom=padding.calculateBottomPadding())) {
                val secundaria=navegacion.secundaria
                if(secundaria!=null) {
                    when {
                        secundaria==SecundariaMyCar.DIAGNOSTICO -> ConexionServidorScreen(Modifier.statusBarsPadding())
                        secundaria==SecundariaMyCar.DETALLE && cuenta!=null -> {
                            val idDetalle = vehiculoDetalleId
                            if (idDetalle == null || idDetalle <= 0) {
                                PantallaProximamente("Detalle de vehículo", onVolver={ navegar(navegacion.atras()) })
                            } else {
                                DetalleVehiculoRoute("${cuenta.ciclo}|$idDetalle", idDetalle, cuenta.detalle,
                                    onVolver={ navegar(navegacion.atras()) },
                                    onIniciarSesion={ sesion.sesionRequerida(cuenta.ciclo) },
                                    onActualizarKm={ abrirKilometraje(idDetalle, desdeDetalle = true) },
                                    onEditarDatos={ abrirEdicion(idDetalle) },
                                    onCambioOperativo={
                                        recargaDetalle++
                                        recargaInicio++
                                    },
                                    recargaToken = recargaDetalle,
                                    modifier=Modifier.statusBarsPadding())
                            }
                        }
                        secundaria==SecundariaMyCar.EDITAR_VEHICULO && cuenta!=null -> {
                            val idEdicion = vehiculoDetalleId
                            if (idEdicion == null || idEdicion <= 0) {
                                PantallaProximamente("Editar datos", onVolver={ navegar(navegacion.atras()) })
                            } else {
                                EditarVehiculoRoute(
                                    "${cuenta.ciclo}|$idEdicion", idEdicion, cuenta.edicion,
                                    onVolver={ navegar(navegacion.copy(secundaria = SecundariaMyCar.DETALLE)) },
                                    onGuardado={
                                        recargaDetalle++
                                        recargaInicio++
                                        navegar(navegacion.copy(secundaria = SecundariaMyCar.DETALLE))
                                    },
                                    onIniciarSesion={ sesion.sesionRequerida(cuenta.ciclo) },
                                    modifier=Modifier.statusBarsPadding())
                            }
                        }
                        secundaria==SecundariaMyCar.KILOMETRAJE && cuenta!=null -> {
                            val idKm = vehiculoKmId
                            if (idKm == null || idKm <= 0) {
                                PantallaProximamente("Actualizar kilometraje", onVolver={ navegar(navegacion.atras()) })
                            } else {
                                ActualizarKilometrajeRoute(
                                    "${cuenta.ciclo}|$idKm|s$kmSesion", idKm, cuenta.kilometraje,
                                    onVolver={
                                        if (kmOrigenDetalle && vehiculoDetalleId == idKm) {
                                            kmOrigenDetalle = false
                                            navegar(navegacion.copy(secundaria = SecundariaMyCar.DETALLE))
                                        } else {
                                            vehiculoKmId = null
                                            navegar(navegacion.atras())
                                        }
                                    },
                                    onIniciarSesion={ sesion.sesionRequerida(cuenta.ciclo) },
                                    onActualizado={
                                        recargaInicio++
                                        recargaAlertas++
                                        if (kmOrigenDetalle && vehiculoDetalleId == idKm) recargaDetalle++
                                    },
                                    modifier=Modifier.fillMaxSize().statusBarsPadding())
                            }
                        }
                        secundaria==SecundariaMyCar.PERFIL && cuenta!=null -> {
                            val cerrarSesion = LocalConfirmedLogout.current
                            val factoryPerfil = remember(cuenta.ciclo) {
                                object : ViewModelProvider.Factory {
                                    @Suppress("UNCHECKED_CAST")
                                    override fun <T:ViewModel> create(modelClass:Class<T>):T {
                                        require(modelClass.isAssignableFrom(PerfilViewModel::class.java))
                                        return PerfilViewModel(
                                            cuenta.perfil,
                                            onNombreActualizado = { cuenta.nombrePresentacion.value = it }
                                        ) as T
                                    }
                                }
                            }
                            val perfilVm: PerfilViewModel = viewModel(key="perfil-${cuenta.ciclo}", factory=factoryPerfil)
                            PerfilRoute(
                                vm = perfilVm,
                                preferenciasNotificacion = cuenta.preferenciasNotificacion,
                                onVolver = { navegar(navegacion.atras()) },
                                onSesionInvalida = { sesion.sesionRequerida(cuenta.ciclo) },
                                onCerrarSesion = { cerrarSesion?.invoke() },
                                modifier = Modifier.fillMaxSize().statusBarsPadding()
                            )
                        }
                        secundaria==SecundariaMyCar.NOTIFICACIONES && cuenta!=null -> {
                            NotificacionesRoute(
                                repository = cuenta.notificaciones,
                                onVolver = { navegar(navegacion.atras()) },
                                onAbrirDetalleAlerta = { idVehiculo, idAlerta ->
                                    vehiculoAlertas = idVehiculo
                                    detalleAlertaTrasAtencion = idAlerta
                                    navegar(navegacion.abrir(SeccionMyCar.ALERTAS))
                                },
                                modifier = Modifier.fillMaxSize().statusBarsPadding()
                            )
                        }
                        else -> PantallaProximamente(secundaria.titulo,onVolver={ navegar(navegacion.atras()) })
                    }
                } else if(cuenta==null) {
                    Column(Modifier.fillMaxSize().statusBarsPadding().padding(24.dp),
                        verticalArrangement=Arrangement.spacedBy(16.dp)) {
                        Text("Preparando tu cuenta",style=MaterialTheme.typography.titleLarge)
                        if(acceso.ocupada) CircularProgressIndicator()
                        else {
                            Text(acceso.mensaje ?: "No se pudo cargar tu cuenta.")
                            Button(onClick=sesion::reintentar) { Text("Volver a intentar") }
                        }
                    }
                } else key(cuenta.ciclo) {
                    CompositionLocalProvider(LocalViewModelStoreOwner provides cuenta) {
                        when(navegacion.seccion) {
                            SeccionMyCar.INICIO -> {
                                val factory=remember(cuenta) {
                                    object : ViewModelProvider.Factory {
                                        @Suppress("UNCHECKED_CAST")
                                        override fun <T:ViewModel> create(modelClass:Class<T>):T {
                                            require(modelClass.isAssignableFrom(ResumenInicioViewModel::class.java))
                                            return ResumenInicioViewModel(cuenta.resumen) {
                                                cuenta.nombrePresentacion.value
                                            } as T
                                        }
                                    }
                                }
                                val vm:ResumenInicioViewModel=viewModel(key="rf50-${cuenta.ciclo}",factory=factory)
                                val estado by vm.estado.collectAsStateWithLifecycle()
                                val nombre by cuenta.nombrePresentacion.collectAsStateWithLifecycle()
                                LaunchedEffect(cuenta.ciclo) {
                                    if (cuenta.nombrePresentacion.value == null) {
                                        runCatching { cuenta.perfil.consultar() }.onSuccess {
                                            cuenta.nombrePresentacion.value = it.nombre
                                            vm.actualizarNombre(it.nombre)
                                        }
                                    }
                                }
                                LaunchedEffect(nombre) { vm.actualizarNombre(nombre) }
                                LaunchedEffect(vm, recargaInicio) { vm.cargar() }
                                LaunchedEffect(estado.fase) {
                                    if(estado.fase==FaseInicio.SIN_SESION) sesion.sesionRequerida(cuenta.ciclo)
                                }
                                HomeScreen(estado,vm::seleccionar,
                                    onVehiculos={ navegar(navegacion.abrir(SeccionMyCar.VEHICULOS)) },
                                    onMantenimientos={ id -> vehiculoMantenimiento=id; navegar(navegacion.abrir(SeccionMyCar.MANTENIMIENTOS)) },
                                    onAlertas={ navegar(navegacion.abrir(SeccionMyCar.ALERTAS)) },
                                    onPerfil={ navegar(navegacion.abrir(SecundariaMyCar.PERFIL)) },
                                    onNotificaciones={ navegar(navegacion.abrir(SecundariaMyCar.NOTIFICACIONES)) },onRecargar=vm::cargar,
                                    onVerVehiculo={ abrirDetalle(it) },
                                    onActualizarKm={ abrirKilometraje(it) },modifier=Modifier.statusBarsPadding())
                            }
                            SeccionMyCar.VEHICULOS -> Column {
                                VehiculosRoute(cuenta.ciclo,cuenta.registro,cuenta.listado,cuenta.pendientes,
                                    onIrInicio={ navegar(navegacion.atras()) },onIniciarSesion={ sesion.sesionRequerida(cuenta.ciclo) },
                                    onVerDetalle={ abrirDetalle(it) },
                                    estadoEnSistema=false,modifier=Modifier.weight(1f),onFormularioAbierto={ formularioAbierto=it })
                            }
                            SeccionMyCar.MANTENIMIENTOS -> {
                                val idKmOverlay = kmOverlayMantenimiento
                                Box(Modifier.fillMaxSize()) {
                                    FlujoHistorialMantenimiento(
                                        onVolverInicio={ navegar(navegacion.atras()) }, historialRepository=cuenta.historial,
                                        mantenimientoRepository=cuenta.mantenimiento,
                                        claveCuenta="${com.mycar.app.BuildConfig.API_BASE_URL}|${cuenta.usuario}",
                                        onIniciarSesion={ sesion.sesionRequerida(cuenta.ciclo) },
                                        onActualizarKm={ abrirKmDesdeMantenimiento(it) },
                                        kilometrajeRepository = cuenta.kilometraje,
                                        idVehiculoInicial=vehiculoMantenimiento, archivoPendiente=cuenta.archivoMantenimiento,
                                        estadoEnSistema=false, onRegistroAbierto={ formularioAbierto=it },
                                        recargaRegistroToken = recargaMantenimiento,
                                        onProgramarAlerta = { abrirProgramarDesdeRf17(it) },
                                        talleresRepository = cuenta.talleres)
                                    if (idKmOverlay != null) {
                                        Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                                            ActualizarKilometrajeRoute(
                                                "${cuenta.ciclo}|mant-$idKmOverlay|s$kmSesion", idKmOverlay, cuenta.kilometraje,
                                                onVolver={ kmOverlayMantenimiento = null },
                                                onIniciarSesion={ sesion.sesionRequerida(cuenta.ciclo) },
                                                onActualizado={
                                                    recargaInicio++
                                                    recargaMantenimiento++
                                                    kmOverlayMantenimiento = null
                                                },
                                                modifier=Modifier.statusBarsPadding())
                                        }
                                    }
                                }
                            }
                            SeccionMyCar.ALERTAS -> {
                                var vehiculosAlertas by remember(cuenta.ciclo) {
                                    mutableStateOf<List<Pair<Long, String>>>(emptyList())
                                }
                                // Mismo origen que Inicio (listado ACTIVO). RF17 contexto no es la fuente de vehículos.
                                LaunchedEffect(cuenta.ciclo, recargaAlertas) {
                                    val lista = runCatching {
                                        cuenta.listado.listar("ACTIVO", "").vehiculos.map {
                                            it.idVehiculo to "${it.marca} ${it.modelo} · ${it.placa}"
                                        }
                                    }.getOrElse {
                                        runCatching {
                                            cuenta.mantenimiento.contexto().vehiculos.map { v ->
                                                v.idVehiculo to "${v.marca} ${v.modelo} · ${v.placa}"
                                            }
                                        }.getOrDefault(emptyList())
                                    }
                                    vehiculosAlertas = lista
                                    val idActual = vehiculoAlertas
                                    if (idActual == null || lista.none { it.first == idActual }) {
                                        vehiculoAlertas = vehiculoMantenimiento
                                            ?.takeIf { id -> lista.any { it.first == id } }
                                            ?: lista.firstOrNull()?.first
                                    }
                                }
                                val idProgramar = alertasProgramarId
                                val idKmProgramar = kmOverlayProgramar
                                Box(Modifier.fillMaxSize()) {
                                    if (idProgramar != null) {
                                        ProgramarAlertaRoute(
                                            repository = cuenta.alertas,
                                            idVehiculo = idProgramar,
                                            vehiculos = vehiculosAlertas,
                                            sesionFormulario = alertasSesion,
                                            borradorInicial = borradorAlertaRf17,
                                            onVolver={
                                                alertasProgramarId = null
                                                borradorAlertaRf17 = null
                                            },
                                            onExito={
                                                // G108: volver a Alertas con el mismo vehículo y filtro Todas.
                                                alertasProgramarId = null
                                                borradorAlertaRf17 = null
                                                vehiculoAlertas = idProgramar
                                                alertasFiltroTodasTrasExito = true
                                                recargaAlertas++
                                            },
                                            onActualizarKm = { abrirKmDesdeProgramar(it) },
                                            recargaContextoToken = recargaProgramar,
                                            onIrInicio = {
                                                alertasProgramarId = null
                                                borradorAlertaRf17 = null
                                                navegar(navegacion.abrir(SeccionMyCar.INICIO))
                                            },
                                            modifier=Modifier.statusBarsPadding())
                                    } else {
                                        AlertasRoute(
                                            cuenta.alertas, vehiculosAlertas, vehiculoAlertas,
                                            onProgramar={ abrirProgramarAlerta(it) },
                                            mantenimientoRepository = cuenta.mantenimiento,
                                            claveCuentaBorrador = "${com.mycar.app.BuildConfig.API_BASE_URL}|${cuenta.usuario}",
                                            archivoPendiente = cuenta.archivoMantenimiento,
                                            onFormularioAtencionAbierto = { formularioAtencionAlerta = it },
                                            detalleInicialId = detalleAlertaTrasAtencion,
                                            onDetalleInicialConsumido = { detalleAlertaTrasAtencion = null },
                                            recargaToken = recargaAlertas,
                                            reiniciarFiltroTodas = alertasFiltroTodasTrasExito,
                                            onReinicioFiltroConsumido = { alertasFiltroTodasTrasExito = false },
                                            talleresRepository = cuenta.talleres,
                                            modifier=Modifier.statusBarsPadding())
                                    }
                                    if (idKmProgramar != null) {
                                        Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                                            ActualizarKilometrajeRoute(
                                                "${cuenta.ciclo}|prog-$idKmProgramar|s$kmSesion", idKmProgramar, cuenta.kilometraje,
                                                onVolver={ kmOverlayProgramar = null },
                                                onIniciarSesion={ sesion.sesionRequerida(cuenta.ciclo) },
                                                onActualizado={
                                                    recargaInicio++
                                                    recargaProgramar++
                                                    kmOverlayProgramar = null
                                                },
                                                modifier=Modifier.statusBarsPadding())
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

    }
}

@Composable
private fun PantallaProximamente(titulo:String,onVolver:()->Unit,mostrarVolver:Boolean=true) {
    Column(Modifier.fillMaxSize().statusBarsPadding().padding(24.dp),verticalArrangement=Arrangement.spacedBy(16.dp)) {
        if(mostrarVolver) TextButton(onClick=onVolver) { Text("Volver") }
        Text(titulo,style=MaterialTheme.typography.headlineMedium)
        Text("Próximamente",style=MaterialTheme.typography.titleLarge)
    }
}
