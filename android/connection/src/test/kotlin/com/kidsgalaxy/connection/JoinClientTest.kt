package com.kidsgalaxy.connection

import com.sun.net.httpserver.HttpExchange
import com.sun.net.httpserver.HttpsConfigurator
import com.sun.net.httpserver.HttpsServer
import okhttp3.OkHttpClient
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File
import java.net.InetSocketAddress
import java.nio.file.Files

/** A real room certificate on a real connection. Only the adult is played. */
class JoinClientTest {
    private val dir: File = Files.createTempDirectory("join").toFile()
    private val ca = TestCa(dir)
    private val store = EnrollmentStore.forDirectory(dir.resolve("enrollment"))
    private val remembered = mutableListOf<QrPayload>()
    private var doorIsOpen = true
    private var state = "waiting"
    private var question = ""
    private var word = ""
    private val server = room()
    private val client = JoinClient(store, MemoryKeys(), { OkHttpClient.Builder() }, { remembered += it })

    @After
    fun stop() = server.stop(0)

    private fun ask() = client.ask("127.0.0.1", server.address.port, "kid")

    @Test
    fun `an allowed tablet keeps the card of the room`() {
        val asked = ask()!!
        assertEquals(JoinAnswer.WAITING, client.hear(asked))
        assertFalse(store.isEnrolled())
        assertEquals(JoinNumber.commitment(word), EnrollmentClient.jsonField(question, "commitment"))
        val csr = EnrollmentClient.jsonField(question, "csr")
        assertEquals(JoinNumber.of("kid", ca.fingerprint, csr, word, ROOM_WORD), asked.number)

        state = "allowed"
        assertEquals(JoinAnswer.LINKED, client.hear(asked))
        assertTrue(store.isEnrolled())
        assertEquals(ca.fingerprint, remembered.single().caFingerprint)
    }

    @Test
    fun `a removed tablet gets a new card with a new key`() {
        store.save("former", "former", "")
        store.saveActiveAlias(TabletKeyStore.ALIAS)
        val asked = ask()!!
        assertEquals(JoinAnswer.WAITING, client.hear(asked))
        assertEquals(TabletKeyStore.ALIAS, store.activeAlias())
        state = "allowed"
        assertEquals(JoinAnswer.LINKED, client.hear(asked))
        assertEquals(TabletKeyStore.STAGING_ALIAS, store.activeAlias())
    }

    @Test
    fun `a refused tablet keeps nothing`() {
        val asked = ask()!!
        state = "refused"
        assertEquals(JoinAnswer.REFUSED, client.hear(asked))
        assertFalse(store.isEnrolled())
    }

    @Test
    fun `the room says nothing while no adult looks`() {
        doorIsOpen = false
        assertNull(ask())
    }

    private fun room(): HttpsServer {
        val server = HttpsServer.create(InetSocketAddress("127.0.0.1", 0), 0)
        server.httpsConfigurator = HttpsConfigurator(ca.roomIdentity())
        server.createContext("/api/join") { exchange ->
            val body = exchange.requestBody.readBytes().decodeToString()
            when {
                exchange.requestMethod != "POST" -> exchange.answer(405, "{}")
                exchange.requestURI.path != "/api/join" -> {
                    word = EnrollmentClient.jsonField(body, "word")
                    exchange.answer(200, if (state == "allowed") card() else """{"state":"$state"}""")
                }
                !doorIsOpen -> exchange.answer(409, """{"code":"join_closed"}""")
                else -> {
                    question = body
                    exchange.answer(200, """{"id":"abc","word":"$ROOM_WORD"}""")
                }
            }
        }
        server.start()
        return server
    }

    private fun card(): String {
        val certificate = ca.issue(EnrollmentClient.jsonField(question, "csr"), "kid")
        return """{"state":"allowed","certificate":${EnrollmentClient.jsonString(certificate)},""" +
            """"ca_certificate":${EnrollmentClient.jsonString(ca.pem)}}"""
    }

    private fun HttpExchange.answer(
        code: Int,
        text: String,
    ) {
        sendResponseHeaders(code, text.toByteArray().size.toLong())
        responseBody.use { it.write(text.toByteArray()) }
    }

    private companion object {
        const val ROOM_WORD = "ffeeddccbbaa99887766554433221100"
    }
}
