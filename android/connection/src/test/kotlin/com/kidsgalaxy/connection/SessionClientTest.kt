package com.kidsgalaxy.connection

import kotlinx.coroutines.runBlocking
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Protocol
import okhttp3.Response
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.IOException

class SessionClientTest {
    private var askedPath = ""
    private var toldName: String? = null

    @Test
    fun `a tablet is removed only when the room says so`() {
        assertTrue(isRemovedWhenTheRoomAnswers(403))
        assertEquals("/api/session", askedPath)
        assertEquals("Tablette%20de%20L%C3%A9o", toldName)
        assertFalse(isRemovedWhenTheRoomAnswers(200))
        assertFalse("the room cannot check cards now", isRemovedWhenTheRoomAnswers(503))
    }

    @Test
    fun `a room that does not answer says nothing about the link`() {
        val offline = OkHttpClient.Builder().addInterceptor { throw IOException("no Wi-Fi") }.build()

        assertFalse(isRemoved(offline))
    }

    private fun isRemovedWhenTheRoomAnswers(code: Int): Boolean =
        isRemoved(
            OkHttpClient
                .Builder()
                .addInterceptor { chain ->
                    askedPath = chain.request().url.encodedPath
                    toldName = chain.request().header("X-Kids-Galaxy-Device-Name")
                    Response
                        .Builder()
                        .request(chain.request())
                        .protocol(Protocol.HTTP_1_1)
                        .code(code)
                        .message("test")
                        .body("{}".toResponseBody("application/json".toMediaType()))
                        .build()
                }.build(),
        )

    private fun isRemoved(client: OkHttpClient): Boolean =
        runBlocking { SessionClient.isRemoved(client, "https://10.0.0.5:8443/", "Tablette de Léo") }
}
