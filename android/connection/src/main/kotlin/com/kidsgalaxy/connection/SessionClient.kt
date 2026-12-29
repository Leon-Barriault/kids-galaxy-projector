package com.kidsgalaxy.connection

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import okhttp3.OkHttpClient
import okhttp3.Request

/** Asks the room whether this tablet card is still allowed. */
object SessionClient {
    /** The answer of the server and of the tablet door to a card that was cancelled or is too old. */
    private const val NOT_LINKED = 403

    /** @return true only when the room says so. A room that does not answer says nothing about the link. */
    suspend fun isRemoved(
        client: OkHttpClient,
        baseUrl: String,
    ): Boolean =
        withContext(Dispatchers.IO) {
            try {
                val request =
                    Request
                        .Builder()
                        .url(baseUrl.trimEnd('/') + "/api/session")
                        .get()
                        .build()
                client.newCall(request).execute().use { response -> response.code == NOT_LINKED }
            } catch (_: Exception) {
                false
            }
        }
}
