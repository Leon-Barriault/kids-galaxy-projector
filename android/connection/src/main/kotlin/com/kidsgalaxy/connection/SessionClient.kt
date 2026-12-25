package com.kidsgalaxy.connection

import okhttp3.OkHttpClient
import okhttp3.Request

/** Asks the room whether this tablet card is still allowed. */
object SessionClient {
    fun isRemoved(
        client: OkHttpClient,
        baseUrl: String,
    ): Boolean =
        try {
            val request =
                Request
                    .Builder()
                    .url(baseUrl.trimEnd('/') + "/api/session")
                    .get()
                    .build()
            client.newCall(request).execute().use { response ->
                response.code == 403
            }
        } catch (_: Exception) {
            false
        }
}
