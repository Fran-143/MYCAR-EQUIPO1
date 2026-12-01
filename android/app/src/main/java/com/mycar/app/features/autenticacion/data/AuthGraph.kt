package com.mycar.app.features.autenticacion.data

import android.content.Context
import com.mycar.app.BuildConfig
import com.mycar.app.features.autenticacion.domain.PrivacyPolicyConfiguration
import okhttp3.OkHttpClient
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

/** Una sola instancia por proceso, sin logger HTTP, caché, cookies ni reintentos de POST. */
object AuthGraph {
    fun privacyPolicy() = PrivacyPolicyConfiguration.configured(
        BuildConfig.PRIVACY_SOURCE, BuildConfig.PRIVACY_VERSION, BuildConfig.PRIVACY_DOCUMENT_URL)

    @Volatile private var instance: AuthRepository? = null
    fun repository(context: Context): AuthRepository = instance ?: synchronized(this) {
        instance ?: run {
            val app = context.applicationContext
            val client = OkHttpClient.Builder()
                .retryOnConnectionFailure(true)
                .followRedirects(false)
                .followSslRedirects(false)
                .connectTimeout(25, TimeUnit.SECONDS)
                .readTimeout(45, TimeUnit.SECONDS)
                // emitir OTP + Brevo puede superar 45s en cold start de Render
                .callTimeout(75, TimeUnit.SECONDS)
                .build()
            val retrofit = Retrofit.Builder().baseUrl(BuildConfig.API_BASE_URL)
                .client(client).addConverterFactory(GsonConverterFactory.create()).build()
            val api = retrofit.create(AuthApi::class.java)
            AuthRepository(api, KeystoreCredentialStore(app, BuildConfig.API_BASE_URL),
                registrationPolicy = privacyPolicy(),
                clearPrivateData = { com.mycar.app.features.sesion.data.DatosPrivadosSesion.limpiar(app) },
                onSessionReady = { access, installation ->
                    com.mycar.app.features.push.data.PushTokenSync.registrarTrasSesion(
                        app, access, installation, forzar = true
                    )
                },
                onSessionClosing = { access, installation ->
                    com.mycar.app.features.push.data.PushTokenSync.desvincularAlCerrar(access, installation)
                })
                .also { instance = it; recoveryInstance = RecoveryRepository(retrofit.create(RecoveryApi::class.java)) }
        }
    }

    @Volatile private var recoveryInstance: RecoveryRepository? = null
    fun recovery(context: Context): RecoveryRepository {
        repository(context)
        return recoveryInstance!!
    }
}
