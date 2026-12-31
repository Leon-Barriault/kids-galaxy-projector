package com.kidsgalaxy.connection

import android.content.Context
import android.os.Build
import android.provider.Settings
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.net.URLEncoder
import javax.net.ssl.SSLHandshakeException

/** The name that the owner gave to this device. The room shows it in its list of tablets. */
fun Context.deviceName(): String =
    runCatching { Settings.Global.getString(contentResolver, Settings.Global.DEVICE_NAME) }
        .getOrNull()
        ?.takeIf { it.isNotBlank() }
        ?: Build.MODEL.orEmpty()

enum class LinkCheck {
    FINE,

    /** The room says that the card of this tablet was cancelled or is too old. */
    REFUSED,

    /** A room answers, and it is not the one that this tablet belongs to. */
    OTHER_ROOM,

    /** Nobody answers, or the answer says nothing about the link. */
    NO_ANSWER,
}

/** Asks the room whether this tablet card is still allowed, and says which device this is. */
object SessionClient {
    /** The answer of the server and of the tablet door to a card that was cancelled or is too old. */
    private const val NOT_LINKED = 403

    /** A header holds plain letters only. A name may hold any. */
    private fun asHeader(name: String): String = URLEncoder.encode(name, "UTF-8").replace("+", "%20")

    suspend fun check(
        client: OkHttpClient,
        baseUrl: String,
        deviceName: String = "",
    ): LinkCheck =
        withContext(Dispatchers.IO) {
            try {
                val request =
                    Request
                        .Builder()
                        .url(baseUrl.trimEnd('/') + "/api/session")
                        .header("X-Kids-Galaxy-Device-Name", asHeader(deviceName))
                        .get()
                        .build()
                client.newCall(request).execute().use { response ->
                    when {
                        response.isSuccessful -> LinkCheck.FINE
                        response.code == NOT_LINKED -> LinkCheck.REFUSED
                        else -> LinkCheck.NO_ANSWER
                    }
                }
            } catch (_: SSLHandshakeException) {
                if (isOtherRoom(client, baseUrl)) LinkCheck.OTHER_ROOM else LinkCheck.NO_ANSWER
            } catch (_: Exception) {
                LinkCheck.NO_ANSWER
            }
        }

    /**
     * Every room gives its certificate the same name, so only the fingerprint tells them apart. With a
     * wrong date on the tablet no certificate is valid, and nothing is learned here.
     */
    private fun isOtherRoom(
        client: OkHttpClient,
        baseUrl: String,
    ): Boolean {
        val own =
            client.x509TrustManager
                ?.acceptedIssuers
                .orEmpty()
                .map { PinnedTls.sha256(it.encoded) }
        val answered = mutableListOf<String>()
        runCatching {
            val request = Request.Builder().url(baseUrl).build()
            val builder = client.newBuilder()
            PinnedTls.learn(builder, request.url.host) { answered += it }
            builder
                .build()
                .newCall(request)
                .execute()
                .close()
        }
        return answered.any { it !in own }
    }
}
