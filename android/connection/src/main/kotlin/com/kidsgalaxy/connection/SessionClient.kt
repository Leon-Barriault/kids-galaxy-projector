package com.kidsgalaxy.connection

import android.content.Context
import android.os.Build
import android.provider.Settings
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request
import java.net.URLEncoder

/** The name that the owner gave to this device. The room shows it in its list of tablets. */
fun Context.deviceName(): String =
    runCatching { Settings.Global.getString(contentResolver, Settings.Global.DEVICE_NAME) }
        .getOrNull()
        ?.takeIf { it.isNotBlank() }
        ?: Build.MODEL.orEmpty()

/** Asks the room whether this tablet card is still allowed, and says which device this is. */
object SessionClient {
    /** The answer of the server and of the tablet door to a card that was cancelled or is too old. */
    private const val NOT_LINKED = 403

    /** A header holds plain letters only. A name may hold any. */
    private fun asHeader(name: String): String = URLEncoder.encode(name, "UTF-8").replace("+", "%20")

    /** @return true only when the room says so. A room that does not answer says nothing about the link. */
    suspend fun isRemoved(
        client: OkHttpClient,
        baseUrl: String,
        deviceName: String = "",
    ): Boolean =
        withContext(Dispatchers.IO) {
            try {
                val request =
                    Request
                        .Builder()
                        .url(baseUrl.trimEnd('/') + "/api/session")
                        .header("X-Kids-Galaxy-Device-Name", asHeader(deviceName))
                        .get()
                        .build()
                client.newCall(request).execute().use { response -> response.code == NOT_LINKED }
            } catch (_: Exception) {
                false
            }
        }
}
