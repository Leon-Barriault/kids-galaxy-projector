package com.kidsgalaxy.connection

import android.content.Context
import android.util.Log
import com.google.gson.Gson
import okhttp3.OkHttpClient
import okhttp3.logging.HttpLoggingInterceptor
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.util.concurrent.TimeUnit

/**
 * Timeouts and identity for one tablet HTTP client.
 *
 * Kid and manager apps keep their own certificate asset, debug flag, and
 * timeout budget. The OkHttp/Retrofit construction itself lives here so the
 * two APKs cannot drift.
 */
data class GalaxyHttpConfig(
    val useMutualTls: Boolean,
    val clientCertificateAsset: String,
    val certificatePassword: String,
    val enableDebugLogging: Boolean,
    val connectTimeoutSeconds: Long = 8,
    val readTimeoutSeconds: Long = 20,
    val writeTimeoutSeconds: Long? = null,
    val retryOnConnectionFailure: Boolean = false,
    val mtlsLogTag: String? = null,
    val mtlsLogMessage: String? = null,
)

/** Shared OkHttp and Retrofit factory for the kid and manager tablets. */
object GalaxyHttp {
    fun normalizedBaseUrl(baseUrl: String): String = baseUrl.trimEnd('/') + "/"

    fun client(
        context: Context,
        config: GalaxyHttpConfig,
    ): OkHttpClient {
        val builder =
            OkHttpClient
                .Builder()
                .connectTimeout(config.connectTimeoutSeconds, TimeUnit.SECONDS)
                .readTimeout(config.readTimeoutSeconds, TimeUnit.SECONDS)
                .acceptUiLanguage(context.applicationContext)

        config.writeTimeoutSeconds?.let { seconds ->
            builder.writeTimeout(seconds, TimeUnit.SECONDS)
        }
        if (config.retryOnConnectionFailure) {
            builder.retryOnConnectionFailure(true)
        }
        builder.dns(
            GalaxyDiscoveryDns(SharedPreferencesGalaxyHostBindingStore(context.applicationContext)),
        )

        if (config.enableDebugLogging) {
            builder.addInterceptor(
                HttpLoggingInterceptor().apply {
                    level = HttpLoggingInterceptor.Level.BASIC
                },
            )
        }

        if (config.useMutualTls &&
            MutualTls.hasIdentity(context.applicationContext, config.clientCertificateAsset)
        ) {
            MutualTls.apply(
                context = context.applicationContext,
                builder = builder,
                clientCertificateAsset = config.clientCertificateAsset,
                password = config.certificatePassword.toCharArray(),
            )
            val tag = config.mtlsLogTag
            val message = config.mtlsLogMessage
            if (!tag.isNullOrBlank() && !message.isNullOrBlank()) {
                Log.i(tag, message)
            }
        }

        return builder.build()
    }

    fun retrofit(
        baseUrl: String,
        client: OkHttpClient,
        json: Gson = Gson(),
    ): Retrofit =
        Retrofit
            .Builder()
            .baseUrl(normalizedBaseUrl(baseUrl))
            .client(client)
            .addConverterFactory(GsonConverterFactory.create(json))
            .build()

    inline fun <reified T> create(
        context: Context,
        baseUrl: String,
        config: GalaxyHttpConfig,
        json: Gson = Gson(),
    ): T = retrofit(baseUrl, client(context, config), json).create(T::class.java)
}
