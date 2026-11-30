package com.mycar.app.features.sesion.data

import com.mycar.app.features.sesion.domain.CredencialesSesion
import okhttp3.*
import okhttp3.HttpUrl.Companion.toHttpUrl
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.ResponseBody.Companion.toResponseBody
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.io.IOException
import java.util.concurrent.atomic.AtomicBoolean
import com.mycar.app.features.autenticacion.data.SessionRequired
import java.util.concurrent.TimeUnit

object ClientesSesion {
    fun publico(baseUrl: String): Retrofit = Retrofit.Builder().baseUrl(baseUrl)
        .client(OkHttpClient.Builder().retryOnConnectionFailure(false).followRedirects(false)
            .followSslRedirects(false).callTimeout(20, TimeUnit.SECONDS).build())
        .addConverterFactory(GsonConverterFactory.create()).build()
}

class ClienteVehiculosAutenticado(baseUrl: String, autorizacion: () -> String, alCaducar: () -> Unit = {}) {
    // Compatibilidad de las pruebas antiguas; el host real usa exclusivamente AuthRepository.
    constructor(baseUrl: String, credenciales: CredencialesSesion, alCaducar: () -> Unit = {}) : this(
        baseUrl, { try { credenciales.autorizacion() } catch (_: IOException) { throw SessionRequired() } }, alCaducar)
    private val activo = AtomicBoolean(true)
    private val origen = baseUrl.toHttpUrl()
    private val cliente = OkHttpClient.Builder().retryOnConnectionFailure(false).followRedirects(false)
        .followSslRedirects(false).callTimeout(30, TimeUnit.SECONDS)
        .addInterceptor { cadena ->
            val r = cadena.request()
            if (r.url.scheme != origen.scheme || r.url.host != origen.host || r.url.port != origen.port)
                throw IOException("Origen HTTP no autorizado")
            if (!activo.get()) throw IOException("El ciclo de cuenta terminó")
            // SessionRequired y fallos de renovación (RETRY) → 401, no "sin conexión".
            val prueba = try {
                autorizacion()
            } catch (cancelada: kotlin.coroutines.cancellation.CancellationException) {
                throw cancelada
            } catch (_: SessionRequired) {
                null
            } catch (_: IOException) {
                null
            } catch (_: Exception) {
                null
            }
            if (prueba == null) {
                alCaducar()
                Response.Builder().request(r).protocol(Protocol.HTTP_1_1).code(401).message("Sesión requerida")
                    .body("{\"codigo\":\"SESION_NO_VALIDA\",\"mensaje\":\"Se requiere una sesión válida de MyCar\"}".toResponseBody("application/json".toMediaType())).build()
            } else {
                if (!activo.get()) throw IOException("El ciclo de cuenta terminó")
                val respuesta=cadena.proceed(r.newBuilder().header("Authorization", prueba).build())
                if(respuesta.code==401) alCaducar()
                respuesta
            }
        }.build()
    val retrofit: Retrofit = Retrofit.Builder().baseUrl(baseUrl).client(cliente)
        .addConverterFactory(GsonConverterFactory.create()).build()
    fun cancelar() { activo.set(false); cliente.dispatcher.cancelAll() }
}
