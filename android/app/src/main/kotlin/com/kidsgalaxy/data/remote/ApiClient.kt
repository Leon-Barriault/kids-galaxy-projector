package com.kidsgalaxy.data.remote

import android.content.Context
import com.kidsgalaxy.BuildConfig
import com.kidsgalaxy.connection.GalaxyHttp
import com.kidsgalaxy.connection.GalaxyHttpConfig
import okhttp3.OkHttpClient

/** Builds the drawing tablet API client for the selected galaxy. */
object ApiClient {
    private const val TAG = "KidsGalaxyApi"
    private const val CLIENT_CERT_ASSET = "client.p12"

    fun httpClient(
        context: Context,
        useMutualTls: Boolean = BuildConfig.USE_MTLS,
    ): OkHttpClient = GalaxyHttp.client(context, config(useMutualTls))

    fun create(
        context: Context,
        baseUrl: String = BuildConfig.SERVER_BASE_URL,
        useMutualTls: Boolean = BuildConfig.USE_MTLS,
    ): PlanetApi = GalaxyHttp.create(context, baseUrl, config(useMutualTls))

    private fun config(useMutualTls: Boolean): GalaxyHttpConfig =
        GalaxyHttpConfig(
            useMutualTls = useMutualTls,
            clientCertificateAsset = CLIENT_CERT_ASSET,
            certificatePassword = BuildConfig.CLIENT_CERT_PASSWORD,
            enableDebugLogging = BuildConfig.DEBUG,
            readTimeoutSeconds = 20,
            writeTimeoutSeconds = 20,
            retryOnConnectionFailure = true,
            mtlsLogTag = TAG,
            mtlsLogMessage = "mTLS enabled - presenting kid tablet certificate",
        )
}
