package com.kidsgalaxy.connection

import com.sun.net.httpserver.HttpsConfigurator
import com.sun.net.httpserver.HttpsServer
import kotlinx.coroutines.runBlocking
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Protocol
import okhttp3.Response
import okhttp3.ResponseBody.Companion.toResponseBody
import org.junit.Assert.assertEquals
import org.junit.Test
import java.io.IOException
import java.net.InetSocketAddress
import java.nio.file.Files
import javax.net.ssl.SSLContext

class SessionClientTest {
    private var askedPath = ""
    private var toldName: String? = null

    @Test
    fun `a tablet is removed only when the room says so`() {
        assertEquals(LinkCheck.REFUSED, checkWhenTheRoomAnswers(403))
        assertEquals("/api/session", askedPath)
        assertEquals("Tablette%20de%20L%C3%A9o", toldName)
        assertEquals(LinkCheck.FINE, checkWhenTheRoomAnswers(200))
        assertEquals("the room cannot check cards now", LinkCheck.NO_ANSWER, checkWhenTheRoomAnswers(503))
    }

    @Test
    fun `a room that does not answer says nothing about the link`() {
        val offline = OkHttpClient.Builder().addInterceptor { throw IOException("no Wi-Fi") }.build()

        assertEquals(LinkCheck.NO_ANSWER, check(offline))
    }

    @Test
    fun `the room of this tablet is known by its certificate`() {
        val room = newRoom()
        assertEquals(LinkCheck.FINE, checkAt(room.roomIdentity(), tabletOf(room)))
    }

    @Test
    fun `a room with another certificate is another room`() {
        assertEquals(LinkCheck.OTHER_ROOM, checkAt(newRoom().roomIdentity(), tabletOf(newRoom())))
    }

    @Test
    fun `a certificate that is too old is not another room`() {
        val room = newRoom()
        assertEquals(LinkCheck.NO_ANSWER, checkAt(room.roomIdentity(endDate = "20200102000000Z"), tabletOf(room)))
        // A tablet with a wrong date sees every room like this.
        assertEquals(LinkCheck.NO_ANSWER, checkAt(newRoom().roomIdentity(endDate = "20200102000000Z"), tabletOf(room)))
    }

    private fun newRoom() = TestCa(Files.createTempDirectory("room").toFile())

    private fun tabletOf(room: TestCa): OkHttpClient {
        val trust = MutualTls.trustManagerFromPem(room.pem)
        val context = SSLContext.getInstance("TLS").apply { init(null, arrayOf(trust), null) }
        return OkHttpClient.Builder().sslSocketFactory(context.socketFactory, trust).build()
    }

    private fun checkAt(
        identity: SSLContext,
        tablet: OkHttpClient,
    ): LinkCheck {
        val server = HttpsServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        server.httpsConfigurator = HttpsConfigurator(identity)
        server.createContext("/") { exchange ->
            exchange.sendResponseHeaders(200, -1)
            exchange.close()
        }
        server.start()
        try {
            return runBlocking { SessionClient.check(tablet, "https://127.0.0.1:${server.address.port}/") }
        } finally {
            server.stop(0)
        }
    }

    private fun checkWhenTheRoomAnswers(code: Int): LinkCheck =
        check(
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

    private fun check(client: OkHttpClient): LinkCheck =
        runBlocking { SessionClient.check(client, "https://10.0.0.5:8443/", "Tablette de Léo") }
}
