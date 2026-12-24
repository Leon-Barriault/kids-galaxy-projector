package com.kidsgalaxy.manager.data

import android.content.Context
import com.kidsgalaxy.connection.GalaxyHttp
import com.kidsgalaxy.connection.GalaxyHttpConfig
import com.kidsgalaxy.manager.BuildConfig
import okhttp3.OkHttpClient

/** HTTP client for whichever galaxy the volunteer selected. */
object ApiFactory {
    private const val MANAGER_CERT_ASSET = "manager.p12"
    private const val DEFAULT_READ_TIMEOUT_SECONDS = 15L

    fun httpClient(
        context: Context,
        useMutualTls: Boolean = BuildConfig.USE_MTLS,
        readTimeoutSeconds: Long = DEFAULT_READ_TIMEOUT_SECONDS,
    ): OkHttpClient = GalaxyHttp.client(context, config(useMutualTls, readTimeoutSeconds))

    fun create(
        context: Context,
        baseUrl: String = BuildConfig.SERVER_BASE_URL,
        useMutualTls: Boolean = BuildConfig.USE_MTLS,
        readTimeoutSeconds: Long = DEFAULT_READ_TIMEOUT_SECONDS,
    ): ManagerApi = GalaxyHttp.create(context, baseUrl, config(useMutualTls, readTimeoutSeconds))

    private fun config(
        useMutualTls: Boolean,
        readTimeoutSeconds: Long,
    ): GalaxyHttpConfig =
        GalaxyHttpConfig(
            useMutualTls = useMutualTls,
            clientCertificateAsset = MANAGER_CERT_ASSET,
            certificatePassword = BuildConfig.CLIENT_CERT_PASSWORD,
            enableDebugLogging = BuildConfig.DEBUG,
            readTimeoutSeconds = readTimeoutSeconds,
        )
}
